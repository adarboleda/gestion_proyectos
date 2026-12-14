"""Tablas, JSON y reporte de las explicaciones: formato, honestidad y determinismo (015)."""
import csv
import io
import json

from explicabilidad.config import ARTEFACTOS, AVISO, AVISO_LIMITE
from explicabilidad.reporte import construir_artefactos


def _registro(metodo="shap", supera=True, corrida="R63", instante=50, sensores=("P", "WECS", "LVPZ")):
    principales = [{"sensor": s, "aporte": 0.5 - 0.1 * i, "unidad": "bar", "frase": f"Frase de {s}."}
                   for i, s in enumerate(sensores)]
    return {
        "etapa": "etapa1", "corrida": corrida, "clase_real": "LOCA", "familia_real": "LOCA",
        "instante_s": instante, "diagnostico": "LOCA", "firme": True, "clase_explicada": "LOCA",
        "metodo": metodo, "motivo_metodo": "", "principal": True, "k": 3,
        "aportes": {"P": 0.5, "WECS": 0.4, "LVPZ": 0.3, "TAVG": 0.0},
        "principales": principales, "caida_top": 0.8 if supera else 0.0, "caida_azar": 0.1,
        "supera_azar": supera,
    }


def _resultado(shap=True, supera=True, tiempo=0.2):
    registros = [_registro("oclusion", supera, "R63", 50), _registro("oclusion", supera, "R63", 70)]
    acuerdos, tiempos = [], [{"etapa": "etapa1", "metodo": "oclusion", "segundos": tiempo}]
    if shap:
        registros += [_registro("shap", supera, "R63", 50), _registro("shap", supera, "R63", 70)]
        acuerdos = [{"etapa": "etapa1", "corrida": "R63", "familia_real": "LOCA", "instante_s": 50, "k": 3,
                     "coincidencia": 3, "correlacion": 0.9}]
        tiempos.append({"etapa": "etapa1", "metodo": "shap", "segundos": tiempo * 3})
    return {"registros": registros, "acuerdos": acuerdos, "tiempos": tiempos, "errores": []}


def _configuracion(shap=True):
    return {"semilla": 42, "instantes_s": [10, 30], "instante_norm_s": 60, "shap": "0.54.1" if shap else None,
            "usar_shap": shap, "referencia": {"etapa1": ["R31"], "etapa2": ["R31"]}, "corridas_prueba": 13}


def _leer(texto):
    return list(csv.DictReader(io.StringIO(texto)))


def test_publica_los_siete_archivos():
    a = construir_artefactos(_resultado(), {"registros": [], "acuerdos": [], "tiempos": [], "errores": []},
                             _configuracion())
    assert tuple(sorted(a)) == tuple(sorted(ARTEFACTOS))


def test_los_csv_tienen_las_columnas_del_contrato_y_seis_decimales():
    a = construir_artefactos(_resultado(), {"registros": [], "acuerdos": [], "tiempos": [], "errores": []},
                             _configuracion())
    filas = _leer(a["explicaciones.csv"])
    assert list(filas[0]) == ["etapa", "corrida", "clase_real", "instante_s", "diagnostico", "clase_explicada",
                              "metodo", "motivo_metodo", "rango", "sensor", "aporte", "frase"]
    assert filas[0]["aporte"] == "0.500000" and filas[0]["frase"]
    assert list(_leer(a["resumen_sensores.csv"])[0]) == [
        "etapa", "familia_real", "metodo", "sensor", "veces_entre_primeros", "diagnosticos", "frecuencia",
        "aporte_medio"]
    assert list(_leer(a["fidelidad.csv"])[0]) == [
        "etapa", "metodo", "familia_real", "diagnosticos", "caida_media_top", "caida_media_azar",
        "fraccion_supera_azar"]
    assert list(_leer(a["acuerdo.csv"])[0]) == [
        "etapa", "familia_real", "diagnosticos", "coincidencia_media", "correlacion_media"]
    assert list(_leer(a["tiempos.csv"])[0]) == ["etapa", "metodo", "n", "mediana_s", "p95_s"]


def test_el_orden_es_determinista_aunque_los_registros_lleguen_desordenados():
    vacio = {"registros": [], "acuerdos": [], "tiempos": [], "errores": []}
    normal = _resultado()
    invertido = dict(normal, registros=list(reversed(normal["registros"])))
    a = construir_artefactos(normal, vacio, _configuracion())
    b = construir_artefactos(invertido, vacio, _configuracion())
    assert a == b


def test_el_reporte_y_el_json_llevan_el_aviso_y_las_limitaciones():
    a = construir_artefactos(_resultado(), {"registros": [], "acuerdos": [], "tiempos": [], "errores": []},
                             _configuracion())
    datos = json.loads(a["explicabilidad.json"])
    assert datos["aviso"] and AVISO in a["reporte.txt"] and AVISO_LIMITE in a["reporte.txt"]
    limitaciones = " ".join(datos["limitaciones"]).lower()
    assert "redundantes" in limitaciones and "pocas corridas" in limitaciones and "causal" in limitaciones
    assert datos["configuracion"]["semilla"] == 42


def test_los_resultados_desfavorables_se_reportan_igual():
    a = construir_artefactos(_resultado(supera=False),
                             {"registros": [], "acuerdos": [], "tiempos": [], "errores": []}, _configuracion())
    filas = _leer(a["fidelidad.csv"])
    assert all(f["fraccion_supera_azar"] == "0.000000" for f in filas)
    assert "no supera al azar" in a["reporte.txt"]


def test_sin_shap_el_acuerdo_queda_vacio_y_el_json_lo_declara():
    a = construir_artefactos(_resultado(shap=False),
                             {"registros": [], "acuerdos": [], "tiempos": [], "errores": []},
                             _configuracion(shap=False))
    assert _leer(a["acuerdo.csv"]) == []
    datos = json.loads(a["explicabilidad.json"])
    assert datos["shap_disponible"] is False and "no calculado" in datos["acuerdo_nota"]
    assert "SHAP no se usó" in a["reporte.txt"]


def test_los_tiempos_son_lo_unico_que_depende_de_la_maquina():
    vacio = {"registros": [], "acuerdos": [], "tiempos": [], "errores": []}
    a = construir_artefactos(_resultado(tiempo=0.2), vacio, _configuracion())
    b = construir_artefactos(_resultado(tiempo=9.9), vacio, _configuracion())
    assert a["tiempos.csv"] != b["tiempos.csv"]
    assert {k: v for k, v in a.items() if k != "tiempos.csv"} == {k: v for k, v in b.items() if k != "tiempos.csv"}


def test_los_errores_de_shap_quedan_registrados_en_el_json():
    r = _resultado()
    r["errores"] = [{"corrida": "R63", "instante_s": 50, "motivo": "SHAP falló: x"}]
    a = construir_artefactos(r, {"registros": [], "acuerdos": [], "tiempos": [], "errores": []}, _configuracion())
    assert json.loads(a["explicabilidad.json"])["errores_shap"][0]["motivo"] == "SHAP falló: x"
