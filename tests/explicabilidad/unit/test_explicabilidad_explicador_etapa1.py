"""Explicación del diagnóstico de la Etapa 1 con sensores y frases en unidades físicas (015)."""
import numpy as np
import pytest

pytest.importorskip("torch")

from ayudas_explicabilidad import IDX, serie_etapa1
from explicabilidad.config import AVISO, AVISO_LIMITE
from explicabilidad.explicador import explicar_etapa1


def _coma(valor, decimales=1):
    texto = f"{valor:.{decimales}f}"
    if float(texto) == 0.0:  # igual que las frases: lo que redondea a cero no lleva signo
        texto = texto.lstrip("-")
    return texto.replace(".", ",")


def test_devuelve_hasta_tres_sensores_ordenados_por_aporte_a_favor_de_la_clase(clf1, ref1):
    r = explicar_etapa1(clf1, serie_etapa1("LOCA", 40, 7), ref1, metodo="oclusion")
    assert r["etapa"] == "etapa1" and r["diagnostico"] == "LOCA" and r["firme"] is True
    assert r["instante_s"] == 39 and r["ventana_s"] == 30
    e = r["explicaciones"][0]
    assert e["clase_explicada"] == "LOCA" and e["metodo"] == "oclusion" and e["motivo_metodo"] == ""
    principales = e["principales"]
    assert 1 <= len(principales) <= 3
    assert principales[0]["sensor"] == "P"
    aportes = [p["aporte"] for p in principales]
    assert aportes == sorted(aportes, reverse=True) and min(aportes) >= 0.01
    assert set(e["aportes"]) == set(IDX) and e["probabilidad"] > e["valor_base"]


def test_el_sensor_decisivo_encabeza_trans_y_los_valores_citados_coinciden_con_la_serie(clf1, ref1):
    serie = serie_etapa1("TRANS", 40, 9)
    r = explicar_etapa1(clf1, serie, ref1, metodo="oclusion")
    principal = r["explicaciones"][0]["principales"][0]
    assert principal["sensor"] == "WFWA"
    ventana = serie[-30:, IDX["WFWA"]]
    assert _coma(ventana[0], 0) in principal["frase"] and _coma(ventana[-1], 0) in principal["frase"]
    assert principal["unidad"] == "t/h" and "t/h" in principal["frase"]


def test_un_diagnostico_incierto_explica_las_dos_clases_mas_probables_sin_confirmar(clf1, ref1, monkeypatch):
    monkeypatch.setattr(clf1, "umbral", 1.1)
    r = explicar_etapa1(clf1, serie_etapa1("LOCA", 40, 7), ref1, metodo="oclusion")
    assert r["diagnostico"] == "INCIERTO" and r["firme"] is False
    clases = [e["clase_explicada"] for e in r["explicaciones"]]
    assert len(clases) == 2 and len(set(clases)) == 2 and clases[0] == "LOCA"
    assert "No hay diagnóstico firme" in r["explicaciones"][0]["frase_resumen"]


def test_normal_sin_desviaciones_declara_que_ningun_sensor_se_destaca(clf1, ref1):
    r = explicar_etapa1(clf1, serie_etapa1("NORM", 40, 3), ref1, metodo="oclusion")
    e = r["explicaciones"][0]
    assert r["diagnostico"] == "NORM"
    assert e["principales"] == [] and e["sin_destacado"] is True
    assert "Ningún sensor se destaca" in e["frase_resumen"]


def test_con_shap_el_resultado_tiene_el_mismo_formato(clf1, ref1):
    pytest.importorskip("shap")
    r = explicar_etapa1(clf1, serie_etapa1("LOCA", 40, 7), ref1, metodo="shap", semilla=42)
    e = r["explicaciones"][0]
    assert e["metodo"] == "shap" and e["principales"][0]["sensor"] == "P"
    assert sum(e["aportes"].values()) + e["valor_base"] == pytest.approx(e["probabilidad"], abs=1e-4)


@pytest.mark.parametrize("serie", [np.zeros((40, 25)), np.zeros(40), np.zeros((4, 26))])
def test_forma_o_largo_invalidos_se_rechazan(clf1, ref1, serie):
    with pytest.raises(ValueError):
        explicar_etapa1(clf1, serie, ref1, metodo="oclusion")


def test_valores_no_finitos_se_rechazan(clf1, ref1):
    serie = serie_etapa1("LOCA", 40, 7)
    serie[3, 2] = np.inf
    with pytest.raises(ValueError, match="finit"):
        explicar_etapa1(clf1, serie, ref1, metodo="oclusion")


def test_metodo_desconocido_se_rechaza(clf1, ref1):
    with pytest.raises(ValueError, match="método"):
        explicar_etapa1(clf1, serie_etapa1("LOCA", 40, 7), ref1, metodo="lime")


def test_alterar_filas_posteriores_al_instante_no_cambia_la_explicacion(clf1, ref1):
    serie = serie_etapa1("LOCA", 60, 11)
    alterada = serie.copy()
    alterada[45:] += 100.0
    a = explicar_etapa1(clf1, serie, ref1, metodo="oclusion", instante=44)
    b = explicar_etapa1(clf1, alterada, ref1, metodo="oclusion", instante=44)
    assert a == b and a["instante_s"] == 44


def test_incluye_el_aviso_consultivo_y_la_aclaracion_de_no_causalidad(clf1, ref1):
    r = explicar_etapa1(clf1, serie_etapa1("LOCA", 40, 7), ref1, metodo="oclusion")
    assert r["aviso"] == AVISO and r["aviso_limite"] == AVISO_LIMITE
    resumen = r["explicaciones"][0]["frase_resumen"]
    assert AVISO in resumen and "no la causa física" in resumen and "regla de ATWS" in resumen
