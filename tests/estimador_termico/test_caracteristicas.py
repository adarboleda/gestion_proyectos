"""Pruebas unitarias para extracción causal de características y transformación DNBR (T003)."""
import numpy as np
import pytest

from estimador_termico.caracteristicas import (
    ajustar_escalador,
    aplicar_escalador,
    extraer_caracteristicas_causales,
    extraer_objetivos,
    invertir_objetivos,
    transformar_objetivos,
)
from estimador_termico.config import DNBR_ACOTADO
from preparacion_pwr3l.config import PASOS, VARIABLES_ENTRADA


def test_dimension_130_y_causalidad_estricta(sinteticas):
    serie = sinteticas.corridas[5].serie[:, : len(VARIABLES_ENTRADA)].copy()
    feat = extraer_caracteristicas_causales(serie)
    assert feat.shape == (PASOS, 5 * len(VARIABLES_ENTRADA))
    assert feat.shape[1] == 130
    assert feat.dtype == np.float32
    # En t=0 los valores relativos y la std acumulada deben ser exactamente 0
    np.testing.assert_allclose(feat[0, :26], 0.0, atol=1e-6)
    np.testing.assert_allclose(feat[0, 104:130], 0.0, atol=1e-6)

    # Alterar el futuro (> tau) no puede modificar feat[:tau+1]
    tau = 40
    serie_mod = serie.copy()
    serie_mod[tau + 1 :] += 999.0
    feat_mod = extraer_caracteristicas_causales(serie_mod)
    np.testing.assert_array_equal(feat[: tau + 1], feat_mod[: tau + 1])


def test_transformacion_e_inversion_log_sin_negativos():
    y_raw = np.array([[1e-9, 150.0], [2.3, 330.0], [11500.0, 600.0]], dtype=np.float32)
    y_trans = transformar_objetivos(y_raw, modo_dnbr="log")
    assert np.all(np.isfinite(y_trans))
    np.testing.assert_allclose(y_trans[1, 0], np.log(2.3), rtol=1e-5)

    # Incluso con predicciones log muy negativas, la inversión nunca da <= 0
    y_pred_extrema = np.array([[-50.0, 200.0], [0.0, 300.0], [50.0, 500.0]], dtype=np.float32)
    y_fis = invertir_objetivos(y_pred_extrema, modo_dnbr="log")
    assert np.all(y_fis[:, 0] > 0.0)
    assert np.all(np.isfinite(y_fis))


def test_transformacion_e_inversion_acotado_sin_negativos():
    y_raw = np.array([[0.2, 180.0], [2.5, 320.0], [900.0, 550.0]], dtype=np.float32)
    y_trans = transformar_objetivos(y_raw, modo_dnbr="acotado")
    assert np.all(y_trans[:, 0] >= DNBR_ACOTADO[0])
    assert np.all(y_trans[:, 0] <= DNBR_ACOTADO[1])

    y_pred_extrema = np.array([[-10.0, 200.0], [3.0, 300.0], [99.0, 400.0]], dtype=np.float32)
    y_fis = invertir_objetivos(y_pred_extrema, modo_dnbr="acotado")
    assert np.all(y_fis[:, 0] >= DNBR_ACOTADO[0])
    assert np.all(y_fis[:, 0] <= DNBR_ACOTADO[1])


def test_modo_invalido_lanza_error():
    y_raw = np.array([[2.0, 300.0]], dtype=np.float32)
    with pytest.raises(ValueError):
        transformar_objetivos(y_raw, modo_dnbr="invalido")
    with pytest.raises(ValueError):
        invertir_objetivos(y_raw, modo_dnbr="invalido")


def test_extraer_objetivos_y_escalado_con_piso(sinteticas):
    c = sinteticas.corridas[0]
    y_raw = extraer_objetivos(c.serie)
    assert y_raw.shape == (PASOS, 2)
    assert np.all(y_raw[:, 0] > 0.0)

    # Columna constante debe usar piso de std para no dividir entre 0
    datos = np.array([[1.0, 10.0], [1.0, 20.0], [1.0, 30.0]], dtype=np.float32)
    esc = ajustar_escalador(datos, piso_std=1e-2)
    assert esc.escala[0] == pytest.approx(1e-2)
    escalados = aplicar_escalador(esc, datos)
    assert np.all(np.isfinite(escalados))
