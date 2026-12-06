"""Red FNN-SELU, escalado, entrenamiento y predicción (US1, FR-004, FR-005)."""
import math

import numpy as np
import pytest

torch = pytest.importorskip("torch")

from ayudas_busqueda import COL  # noqa: E402
from busqueda_fnn.config import Configuracion, contar_parametros  # noqa: E402
from busqueda_fnn.red import construir_red, entrenar, predecir  # noqa: E402
from preparacion_pwr3l.config import PASOS  # noqa: E402


def test_estructura_de_la_red():
    red = construir_red(32, 5)
    lineales = [m for m in red if isinstance(m, torch.nn.Linear)]
    selus = [m for m in red if isinstance(m, torch.nn.SELU)]
    assert len(lineales) == 6 and len(selus) == 5
    assert lineales[0].in_features == 130 and lineales[-1].out_features == 2
    assert all(l.out_features == 32 for l in lineales[:-1])
    assert isinstance(list(red)[-1], torch.nn.Linear)


@pytest.mark.parametrize("ancho, profundidad", [(10, 6), (32, 3), (256, 6)])
def test_contar_parametros(ancho, profundidad):
    red = construir_red(ancho, profundidad)
    assert sum(p.numel() for p in red.parameters()) == contar_parametros(ancho, profundidad)
    assert contar_parametros(10, 6) == 1882


def test_inicializacion_lecun_normal():
    torch.manual_seed(0)
    red = construir_red(256, 3)
    for capa in [m for m in red if isinstance(m, torch.nn.Linear)]:
        esperado = math.sqrt(1.0 / capa.in_features)
        assert abs(capa.weight.std().item() - esperado) / esperado < 0.1
        assert torch.count_nonzero(capa.bias).item() == 0


def test_entrenar_y_predecir(sinteticas_fnn):
    entrenamiento = sinteticas_fnn[:30]
    estimador = entrenar(entrenamiento, Configuracion(16, 3), epocas=2, semilla=1)
    assert estimador.estado == "completado"
    assert estimador.escalador.n_filas == 30 * PASOS  # ajustado solo con las corridas recibidas
    pred = predecir(estimador, sinteticas_fnn[40])
    assert pred.shape == (PASOS, 2)
    assert pred[:, 0].min() >= 1.0 and pred[:, 0].max() <= 5.0
    assert 300.0 < np.median(pred[:, 1]) < 700.0  # PCT en °C


def test_escalador_solo_con_entrenamiento(sinteticas_fnn):
    a = entrenar(sinteticas_fnn[:20], Configuracion(8, 3), epocas=1, semilla=1)
    b = entrenar(sinteticas_fnn[:20], Configuracion(8, 3), epocas=1, semilla=2)
    np.testing.assert_array_equal(a.escalador.media_x, b.escalador.media_x)
    c = entrenar(sinteticas_fnn[20:40], Configuracion(8, 3), epocas=1, semilla=1)
    assert not np.array_equal(a.escalador.media_y, c.escalador.media_y)


def test_misma_semilla_mismas_predicciones(sinteticas_fnn):
    a = entrenar(sinteticas_fnn[:20], Configuracion(16, 3), epocas=1, semilla=5)
    b = entrenar(sinteticas_fnn[:20], Configuracion(16, 3), epocas=1, semilla=5)
    np.testing.assert_array_equal(predecir(a, sinteticas_fnn[41]), predecir(b, sinteticas_fnn[41]))


def test_perdida_no_finita_es_fallido(sinteticas_fnn):
    corridas = sinteticas_fnn[:10]
    corridas[3].serie[50:60, COL["TPCT"]] = np.inf
    estimador = entrenar(corridas, Configuracion(8, 3), epocas=1, semilla=1)
    assert estimador.estado == "fallido"
