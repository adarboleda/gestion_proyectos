"""Explicación del diagnóstico de la Etapa 2 (rama caliente o fría) con sus dos canales (015)."""
import numpy as np
import pytest

pytest.importorskip("torch")

from ayudas_explicabilidad import serie_etapa2, shapley_exacto
from explicabilidad import explicador as modulo
from explicabilidad.config import AVISO, AVISO_LIMITE
from explicabilidad.explicador import explicar_etapa2
from explicabilidad.juego import juego_etapa2


def test_lista_los_dos_canales_con_aporte_y_una_frase_con_porcentaje(clf2, ref2):
    r = explicar_etapa2(clf2, serie_etapa2("LOCA", 40, 2), "LOCA", ref2, metodo="oclusion")
    assert r["etapa"] == "etapa2" and r["diagnostico"] == "LOCA" and r["firme"] is True
    e = r["explicaciones"][0]
    assert e["clase_explicada"] == "LOCA"
    assert [p["sensor"] for p in e["principales"]] == ["PWR", "PWNT"]
    assert all("%" in p["frase"] and p["unidad"] == "%" for p in e["principales"])
    assert all(p["frase"].startswith("La desviación pico de") for p in e["principales"])


def test_el_canal_decisivo_es_el_primero_en_cada_rama(clf2, ref2):
    caliente = explicar_etapa2(clf2, serie_etapa2("LOCA", 40, 2), "LOCA", ref2, metodo="oclusion")
    assert caliente["explicaciones"][0]["principales"][0]["sensor"] == "PWR"
    fria = explicar_etapa2(clf2, serie_etapa2("LOCAC", 40, 4), "LOCA", ref2, metodo="oclusion")
    assert fria["diagnostico"] == "LOCAC"
    assert fria["explicaciones"][0]["clase_explicada"] == "LOCAC"


def test_si_la_etapa_1_no_dice_loca_responde_no_aplica_sin_calcular(clf2, ref2, monkeypatch):
    llamadas = []
    monkeypatch.setattr(modulo, "juego_etapa2", lambda *a, **k: llamadas.append(1))
    monkeypatch.setattr(modulo.atribucion, "aportes_shap", lambda *a, **k: llamadas.append(2))
    monkeypatch.setattr(modulo.atribucion, "aportes_oclusion", lambda *a, **k: llamadas.append(3))
    for familia in ("NORM", "TRANS", "INCIERTO"):
        r = explicar_etapa2(clf2, serie_etapa2("LOCA", 40, 2), familia, ref2, metodo="shap")
        assert r["diagnostico"] == "NO_APLICA" and r["explicaciones"] == [] and r["firme"] is False
        assert r["aviso"] == AVISO
    assert llamadas == []


def test_un_diagnostico_uncertain_declara_la_abstencion_sin_confirmar_ninguna_rama(clf2, ref2, monkeypatch):
    monkeypatch.setattr(clf2, "umbral", 1.1)
    r = explicar_etapa2(clf2, serie_etapa2("LOCA", 40, 2), "LOCA", ref2, metodo="oclusion")
    assert r["diagnostico"] == "UNCERTAIN" and r["firme"] is False
    assert [e["clase_explicada"] for e in r["explicaciones"]] == ["LOCA", "LOCAC"]
    assert "No hay diagnóstico firme" in r["explicaciones"][0]["frase_resumen"]


def test_con_dos_jugadores_shap_es_exacto(clf2, ref2):
    pytest.importorskip("shap")
    serie = serie_etapa2("LOCA", 40, 2)
    r = explicar_etapa2(clf2, serie, "LOCA", ref2, metodo="shap")
    exacto = shapley_exacto(juego_etapa2(clf2, serie, ref2))
    e = r["explicaciones"][0]
    assert e["metodo"] == "shap"
    assert e["aportes"]["PWR"] == pytest.approx(exacto[0], abs=1e-6)
    assert e["aportes"]["PWNT"] == pytest.approx(exacto[1], abs=1e-6)


@pytest.mark.parametrize("serie", [np.zeros((40, 3)), np.zeros(40), np.zeros((0, 2))])
def test_forma_invalida_se_rechaza(clf2, ref2, serie):
    with pytest.raises(ValueError):
        explicar_etapa2(clf2, serie, "LOCA", ref2, metodo="oclusion")


def test_incluye_el_aviso_y_la_aclaracion_de_no_causalidad(clf2, ref2):
    r = explicar_etapa2(clf2, serie_etapa2("LOCA", 40, 2), "LOCA", ref2, metodo="oclusion")
    assert r["aviso"] == AVISO and r["aviso_limite"] == AVISO_LIMITE
    resumen = r["explicaciones"][0]["frase_resumen"]
    assert AVISO in resumen and "no la causa física" in resumen and "regla de ATWS" in resumen


def test_la_frase_del_canal_no_distingue_subio_de_estable(clf2, ref2):
    r = explicar_etapa2(clf2, serie_etapa2("LOCA", 40, 2), "LOCA", ref2, metodo="oclusion")
    for p in r["explicaciones"][0]["principales"]:
        assert "estable" not in p["frase"] and "bajó" not in p["frase"] and "pasó de" in p["frase"]
