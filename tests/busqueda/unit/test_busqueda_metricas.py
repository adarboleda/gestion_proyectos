"""Métricas por región, error combinado y resumen entre particiones (US1, FR-007, FR-008)."""
import math

import numpy as np
import pytest

from busqueda_fnn.busqueda import ResultadoParticion
from busqueda_fnn.config import Configuracion
from busqueda_fnn.metricas import error_combinado, escalas_region, metricas_region, resumir


def test_metricas_region():
    y = np.array([[2.0, 500.0], [3.0, 510.0], [4.0, 520.0], [5.0, 530.0]])
    pred = np.array([[2.5, 500.0], [3.0, 515.0], [4.0, 520.0], [9.0, 0.0]])
    mascara = np.array([True, True, True, False])
    m = metricas_region(y, pred, mascara)
    assert m["dnbr"]["mae"] == pytest.approx(0.5 / 3)
    assert m["dnbr"]["rmse"] == pytest.approx(math.sqrt(0.25 / 3))
    assert m["dnbr"]["r2"] == pytest.approx(1 - 0.25 / 2.0)
    assert m["pct"]["mae"] == pytest.approx(5 / 3)
    assert m["pct"]["r2"] == pytest.approx(1 - 25 / 200)


def test_metricas_region_vacia_y_sin_varianza():
    y = np.array([[2.0, 500.0], [2.0, 500.0]])
    assert metricas_region(y, y, np.array([False, False])) is None
    m = metricas_region(y, y + 1, np.array([True, True]))
    assert m["dnbr"]["r2"] is None and m["dnbr"]["mae"] == pytest.approx(1.0)


def test_error_combinado():
    m = {"dnbr": {"mae": 0.1}, "pct": {"mae": 4.0}}
    escala = {"dnbr": 0.2, "pct": 10.0}
    assert error_combinado(m, escala) == pytest.approx((0.5 + 0.4) / 2)
    assert error_combinado(None, escala) is None


def test_escalas_region(sinteticas_fnn):
    from busqueda_fnn.caracteristicas import apilar

    corridas = sinteticas_fnn[:20]
    _, y, m = apilar(corridas)
    escalas = escalas_region(corridas)
    assert escalas["plena"]["dnbr"] == pytest.approx(y[m, 0].std())
    assert escalas["global"]["pct"] == pytest.approx(y[:, 1].std())


def resultado(conf, particion, plena, global_, estado="completado"):
    metricas = None if estado == "fallido" else {
        "plena": {"dnbr": {"mae": plena, "rmse": plena, "r2": 0.9}, "pct": {"mae": plena, "rmse": plena, "r2": 0.9}},
        "global": {"dnbr": {"mae": global_, "rmse": global_, "r2": 0.8}, "pct": {"mae": global_, "rmse": global_, "r2": 0.8}},
    }
    combinado = {"plena": None, "global": None} if estado == "fallido" else {"plena": plena, "global": global_}
    return ResultadoParticion(conf, particion, estado, {"plena": 10, "global": 40}, metricas,
                              {"plena": {"dnbr": 1.0, "pct": 1.0}, "global": {"dnbr": 1.0, "pct": 1.0}}, combinado, 0.1)


def test_resumir_media_desviacion_y_error_estandar():
    a = Configuracion(32, 3)
    resumenes = resumir([resultado(a, 0, 0.1, 1.0), resultado(a, 1, 0.3, 2.0), resultado(a, 2, 0.2, 3.0)])
    r = resumenes[0]
    assert r["configuracion"] == "32x3" and r["particiones_completadas"] == 3 and r["particiones_totales"] == 3
    assert r["error_combinado"]["plena"]["media"] == pytest.approx(0.2)
    assert r["error_combinado"]["plena"]["desv"] == pytest.approx(0.1)
    assert r["error_combinado"]["plena"]["error_estandar"] == pytest.approx(0.1 / math.sqrt(3))
    assert r["metricas"]["global"]["dnbr"]["mae"]["media"] == pytest.approx(2.0)
    assert r["por_particion"]["plena"] == {0: 0.1, 1: 0.3, 2: 0.2}


def test_resumir_ignora_fallidas():
    a, b = Configuracion(32, 3), Configuracion(64, 3)
    resumenes = resumir([resultado(a, 0, 0.1, 1.0), resultado(a, 1, 0.3, 2.0, "fallido"),
                         resultado(b, 0, 0.5, 1.0), resultado(b, 1, 0.7, 1.0)])
    assert [r["configuracion"] for r in resumenes] == ["32x3", "64x3"]
    assert resumenes[0]["particiones_completadas"] == 1
    assert resumenes[0]["error_combinado"]["plena"]["media"] == pytest.approx(0.1)
    assert resumenes[0]["error_combinado"]["plena"]["desv"] == 0.0
