"""Respaldo por oclusión cuando SHAP no está o falla, y contraste entre métodos (015)."""
import sys

import numpy as np
import pytest

pytest.importorskip("torch")

from ayudas_explicabilidad import serie_etapa1, serie_etapa2
from explicabilidad import atribucion
from explicabilidad.config import MOTIVO_ADITIVIDAD, MOTIVO_SIN_SHAP
from explicabilidad.explicador import explicar_etapa1, explicar_etapa2


def _formato(r):
    e = r["explicaciones"][0]
    return set(r), set(e), set(e["principales"][0])


def test_sin_shap_el_metodo_auto_entrega_por_oclusion_con_el_mismo_formato(clf1, ref1, monkeypatch):
    pytest.importorskip("shap")
    pedido = explicar_etapa1(clf1, serie_etapa1("LOCA", 40, 7), ref1, metodo="oclusion")
    monkeypatch.setitem(sys.modules, "shap", None)
    r = explicar_etapa1(clf1, serie_etapa1("LOCA", 40, 7), ref1, metodo="auto")
    e = r["explicaciones"][0]
    assert e["metodo"] == "oclusion" and e["motivo_metodo"] == MOTIVO_SIN_SHAP
    assert _formato(r) == _formato(pedido)
    assert e["principales"][0]["sensor"] == "P"


def test_un_fallo_de_shap_en_un_diagnostico_no_afecta_al_siguiente(clf1, ref1, monkeypatch):
    pytest.importorskip("shap")
    real = atribucion.aportes_shap
    llamadas = []

    def fallar_la_primera(juego, semilla=42, nsamples=2048):
        llamadas.append(1)
        if len(llamadas) == 1:
            raise ValueError("fallo forzado")
        return real(juego, semilla=semilla, nsamples=nsamples)

    monkeypatch.setattr(atribucion, "aportes_shap", fallar_la_primera)
    serie = serie_etapa1("LOCA", 40, 7)
    primero = explicar_etapa1(clf1, serie, ref1, metodo="auto")["explicaciones"][0]
    segundo = explicar_etapa1(clf1, serie, ref1, metodo="auto")["explicaciones"][0]
    assert primero["metodo"] == "oclusion" and primero["motivo_metodo"] == "SHAP falló: fallo forzado"
    assert segundo["metodo"] == "shap" and segundo["motivo_metodo"] == ""


def test_si_la_aditividad_se_incumple_cae_a_oclusion_con_ese_motivo(clf1, ref1, monkeypatch):
    monkeypatch.setattr(atribucion, "aportes_shap", lambda juego, **k: np.full(juego.jugadores_n, 0.5))
    e = explicar_etapa1(clf1, serie_etapa1("LOCA", 40, 7), ref1, metodo="auto")["explicaciones"][0]
    assert e["metodo"] == "oclusion" and e["motivo_metodo"] == MOTIVO_ADITIVIDAD


def test_metodo_shap_sin_la_biblioteca_lanza_runtime_error(clf1, ref1, monkeypatch):
    monkeypatch.setitem(sys.modules, "shap", None)
    with pytest.raises(RuntimeError, match="SHAP"):
        explicar_etapa1(clf1, serie_etapa1("LOCA", 40, 7), ref1, metodo="shap")


def test_metodo_oclusion_nunca_usa_shap(clf1, ref1, monkeypatch):
    class Centinela:
        def __getattr__(self, nombre):
            raise AssertionError("se usó shap con metodo='oclusion'")

    monkeypatch.setitem(sys.modules, "shap", Centinela())
    r = explicar_etapa1(clf1, serie_etapa1("LOCA", 40, 7), ref1, metodo="oclusion")
    assert r["explicaciones"][0]["metodo"] == "oclusion"


def test_ambos_calcula_los_dos_metodos_y_su_acuerdo(clf1, ref1):
    pytest.importorskip("shap")
    r = explicar_etapa1(clf1, serie_etapa1("LOCA", 40, 7), ref1, metodo="ambos", semilla=42)
    assert [e["metodo"] for e in r["explicaciones"]] == ["shap", "oclusion"]
    assert all(e["principales"][0]["sensor"] == "P" for e in r["explicaciones"])
    acuerdo = r["acuerdos"]["LOCA"]
    assert acuerdo["k"] == 3 and 0 <= acuerdo["coincidencia"] <= 3 and -1.0 <= acuerdo["correlacion"] <= 1.0


def test_ambos_sin_shap_entrega_solo_la_oclusion_y_sin_acuerdo(clf1, ref1, monkeypatch):
    monkeypatch.setitem(sys.modules, "shap", None)
    r = explicar_etapa1(clf1, serie_etapa1("LOCA", 40, 7), ref1, metodo="ambos")
    assert [e["metodo"] for e in r["explicaciones"]] == ["oclusion"]
    assert r["explicaciones"][0]["motivo_metodo"] == MOTIVO_SIN_SHAP
    assert r["acuerdos"] == {}


def test_la_etapa_2_tambien_cae_a_oclusion_y_usa_k_uno_en_el_acuerdo(clf2, ref2, monkeypatch):
    pytest.importorskip("shap")
    r = explicar_etapa2(clf2, serie_etapa2("LOCA", 40, 2), "LOCA", ref2, metodo="ambos")
    assert r["acuerdos"]["LOCA"]["k"] == 1
    monkeypatch.setitem(sys.modules, "shap", None)
    sin = explicar_etapa2(clf2, serie_etapa2("LOCA", 40, 2), "LOCA", ref2, metodo="auto")
    assert sin["explicaciones"][0]["metodo"] == "oclusion"
    assert sin["explicaciones"][0]["motivo_metodo"] == MOTIVO_SIN_SHAP
