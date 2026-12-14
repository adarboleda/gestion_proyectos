"""Medición de latencia extremo a extremo con modelos pequeños sintéticos (KAN-31)."""
import numpy as np
import pytest

torch = pytest.importorskip("torch")

from clasificador_etapa1.modelo import BiLSTMEtapa1  # noqa: E402
from clasificador_etapa1.prediccion import Clasificador as Clasificador1  # noqa: E402
from clasificador_etapa2.prediccion import Clasificador as Clasificador2  # noqa: E402
from estimador_termico.modelo import FNNSELUTermica  # noqa: E402
from estimador_termico.prediccion import EstimadorTermico  # noqa: E402
from latencia_extremo.config import ETAPAS_CON_PEOR_CASO  # noqa: E402
from latencia_extremo.medicion import medir_ciclo, medir_corridas, resumir  # noqa: E402
from preparacion_pwr3l.config import VARIABLES_ENTRADA  # noqa: E402


def _modelos():
    torch.manual_seed(0)
    clas1 = Clasificador1(
        BiLSTMEtapa1(entradas=26, unidades=4, capas=1, dropout=0.0, clases=3),
        {
            "familias": ["NORM", "LOCA", "TRANS"],
            "variables": list(VARIABLES_ENTRADA),
            "escalador": {"media": [0.0] * 26, "escala": [1.0] * 26},
            "umbral": 0.8,
        },
    )
    clas2 = Clasificador2(
        BiLSTMEtapa1(entradas=2, unidades=4, capas=1, dropout=0.0, clases=2),
        {
            "clases": ["LOCA", "LOCAC"],
            "canales": ["PWR", "PWNT"],
            "escalador": {"media": [0.0, 0.0], "escala": [1.0, 1.0]},
            "umbral": 0.8,
        },
    )
    estimador = EstimadorTermico(
        FNNSELUTermica(entradas=130, capas_ocultas=[8] * 6, salidas=2, dropout=0.0),
        {
            "modo_dnbr": "log",
            "aviso": "aviso de prueba",
            "escalador_x": {"media": [0.0] * 130, "escala": [1.0] * 130, "filas_ajuste": 10},
            "escalador_y": {"media": [0.0, 0.0], "escala": [1.0, 1.0], "filas_ajuste": 10},
        },
    )
    return clas1, clas2, estimador


def test_resumir_calcula_percentiles_y_maximo():
    r = resumir(list(range(1, 101)))
    assert r["n"] == 100
    assert r["max_ms"] == pytest.approx(100.0)
    assert r["p50_ms"] == pytest.approx(50.5)
    assert r["p95_ms"] == pytest.approx(95.05)


def test_resumir_rechaza_lista_vacia():
    with pytest.raises(ValueError):
        resumir([])


def test_medir_ciclo_devuelve_las_cuatro_etapas_y_la_misma_estimacion():
    rng = np.random.default_rng(1)
    serie = rng.normal(size=(30, 26))
    canales = rng.normal(size=(30, 2))
    clas1, clas2, estimador = _modelos()

    tiempos, salidas = medir_ciclo(clas1, clas2, estimador, serie, canales)

    assert set(tiempos) == set(ETAPAS_CON_PEOR_CASO)
    assert all(v >= 0.0 for v in tiempos.values())
    esperado = estimador.estimar(serie)
    assert salidas["dnbr"] == pytest.approx(float(esperado["dnbr"][-1]), rel=1e-5)
    assert salidas["pct"] == pytest.approx(float(esperado["pct"][-1]), rel=1e-5)


def test_medir_corridas_cuenta_un_instante_por_muestra_valida():
    rng = np.random.default_rng(2)
    series = rng.normal(size=(2, 30, 26))
    canales = rng.normal(size=(2, 30, 2))
    clas1, clas2, estimador = _modelos()

    r = medir_corridas(clas1, clas2, estimador, series, canales)

    # Desde t = TAU_MIN_S - 1 (4) hasta t = 29, en cada una de las 2 corridas: 26 instantes.
    assert r["instantes"] == 2 * (30 - 5 + 1)
    assert set(r["etapas"]) == set(ETAPAS_CON_PEOR_CASO)
    assert r["total"]["n"] == r["instantes"]
    assert r["total"]["p95_ms"] >= r["total"]["p50_ms"]
