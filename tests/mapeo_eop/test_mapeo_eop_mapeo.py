"""Tabla EOP fija y ventana de alertas térmicas posterior al disparo (KAN-32)."""
import numpy as np
import pytest

from mapeo_eop.config import DNBR_LIMITE, PCT_LIMITE
from mapeo_eop.mapeo import alertas_termicas, procedimiento


def test_mapeo_eop_normal_no_recomienda_procedimiento():
    r = procedimiento("NORM", atws=False)
    assert r["procedimientos"] == []
    assert r["revision_humana"] is False


def test_mapeo_eop_loca_recomienda_e1_y_es12():
    assert procedimiento("LOCA", atws=False)["procedimientos"] == ["E-1", "ES-1.2"]


def test_mapeo_eop_trans_con_atws_recomienda_fr_s1():
    assert procedimiento("TRANS", atws=True)["procedimientos"] == ["FR-S.1"]


def test_mapeo_eop_trans_sin_atws_recomienda_e0():
    assert procedimiento("TRANS", atws=False)["procedimientos"] == ["E-0"]


def test_mapeo_eop_incierto_pide_revision_humana():
    r = procedimiento("INCIERTO", atws=False)
    assert r["procedimientos"] == []
    assert r["revision_humana"] is True


def test_mapeo_eop_rechaza_familia_desconocida():
    with pytest.raises(ValueError):
        procedimiento("OTRA", atws=False)


def _serie(n=30, dnbr=2.0, pct=900.0):
    t = np.arange(n, dtype=float)
    return t, np.full(n, dnbr), np.full(n, pct)


def test_alertas_sin_demanda_no_emiten_nada():
    t, dnbr, pct = _serie(dnbr=0.5, pct=1500.0)
    r = alertas_termicas(dnbr, pct, t, t_disparo=None)
    assert r["alertas"] == []


def test_alertas_no_emiten_antes_del_disparo():
    t, dnbr, pct = _serie()
    dnbr[5] = DNBR_LIMITE - 0.1  # caída antes del disparo en t = 8
    r = alertas_termicas(dnbr, pct, t, t_disparo=8.0)
    assert r["alertas"] == []


def test_alertas_emiten_dnbr_bajo_despues_del_disparo():
    t, dnbr, pct = _serie()
    dnbr[10] = DNBR_LIMITE - 0.1
    r = alertas_termicas(dnbr, pct, t, t_disparo=8.0)
    assert [(a["tipo"], a["t_s"]) for a in r["alertas"]] == [("DNBR", 10.0)]


def test_alertas_emiten_pct_alta_despues_del_disparo():
    t, dnbr, pct = _serie()
    pct[20] = PCT_LIMITE + 1.0
    r = alertas_termicas(dnbr, pct, t, t_disparo=8.0)
    assert [(a["tipo"], a["t_s"]) for a in r["alertas"]] == [("PCT", 20.0)]


def test_alertas_resumen_indica_primer_instante():
    t, dnbr, pct = _serie()
    dnbr[12] = DNBR_LIMITE - 0.2
    pct[15] = PCT_LIMITE + 5.0
    r = alertas_termicas(dnbr, pct, t, t_disparo=8.0)
    assert r["primera_alerta_s"] == 12.0
    assert r["n_alertas"] == 2
