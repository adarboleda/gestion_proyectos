"""Los ocho archivos publicados: contenido, formato, orden determinista y aviso consultivo (016, US5)."""
import csv
import dataclasses
import io
import json
import random
import re

import pytest

pytest.importorskip("torch")

from ayudas_fase4 import clasificador_constante, componentes_sinteticos
from evaluacion_fase4.config import ARTEFACTOS, AVISO, AVISO_LIMITE, COLUMNAS_LINEA
from evaluacion_fase4.explicaciones import explicar_instantes
from evaluacion_fase4.linea_tiempo import armar_linea_tiempo
from evaluacion_fase4.reporte import construir_artefactos
from evaluacion_fase4.resumen import resumir

COLUMNAS_EXPLICACIONES = ["corrida", "clase_real", "instante_s", "etapa", "diagnostico", "firme", "clase_explicada",
                          "metodo", "motivo_metodo", "rango", "sensor", "aporte", "frase", "aviso"]


def _csv(texto):
    return list(csv.reader(io.StringIO(texto)))


@pytest.fixture(scope="module")
def entorno(componentes_base):
    filas = armar_linea_tiempo(componentes_base)
    explicaciones = explicar_instantes(componentes_base, filas, usar_shap=False)
    resumen = resumir(componentes_base, filas, explicaciones)
    return componentes_base, filas, explicaciones, resumen


@pytest.fixture(scope="module")
def archivos(entorno):
    return construir_artefactos(*entorno)


def test_se_construyen_exactamente_los_ocho_archivos(archivos):
    assert sorted(archivos) == sorted(ARTEFACTOS) and len(archivos) == 8
    assert all(isinstance(texto, str) and texto for texto in archivos.values())


def test_las_columnas_son_las_del_contrato_y_los_decimales_llevan_seis_cifras(archivos):
    linea = _csv(archivos["linea_tiempo.csv"])
    assert linea[0] == list(COLUMNAS_LINEA) and len(linea) == 1 + 5 * 300
    assert _csv(archivos["explicaciones.csv"])[0] == COLUMNAS_EXPLICACIONES
    assert _csv(archivos["resumen_familias.csv"])[0][:4] == ["familia_real", "fase", "corridas", "segundos"]
    assert _csv(archivos["alertas.csv"])[0][:3] == ["corrida", "clase_real", "tipo"]
    fila = dict(zip(linea[0], linea[100]))
    for campo in ("p_NORM", "p_LOCA", "p_TRANS", "dnbr_est", "pct_est", "dnbr_real", "pct_real"):
        assert re.fullmatch(r"-?\d+\.\d{6}", fila[campo]), (campo, fila[campo])
    assert fila["segundo"] == "99" or fila["segundo"].isdigit()
    assert fila["revision_humana"] in ("True", "False")
    primera, segunda = dict(zip(linea[0], linea[1])), dict(zip(linea[0], linea[2]))
    assert primera["aviso"] == AVISO and segunda["aviso"] == ""
    assert dict(zip(linea[0], linea[1]))["p_NORM"] == "" and dict(zip(linea[0], linea[1]))["rama"] == ""


def test_el_orden_es_determinista_aunque_las_filas_lleguen_desordenadas(entorno, archivos):
    componentes, filas, explicaciones, resumen = entorno
    azar = random.Random(7)
    revueltas = list(filas)
    azar.shuffle(revueltas)
    registros = list(explicaciones["registros"])
    azar.shuffle(registros)
    otra = construir_artefactos(componentes, revueltas, dict(explicaciones, registros=registros), resumen)
    for nombre in ARTEFACTOS:
        if nombre != "tiempos.csv":
            assert otra[nombre] == archivos[nombre], nombre
    segundos = [int(f[3]) for f in _csv(archivos["linea_tiempo.csv"])[1:301]]
    assert segundos == sorted(segundos)


def test_las_explicaciones_se_publican_por_sensor_con_su_aviso(archivos):
    filas = _csv(archivos["explicaciones.csv"])
    cabecera, cuerpo = filas[0], [dict(zip(filas[0], f)) for f in filas[1:]]
    assert cuerpo and {f["etapa"] for f in cuerpo} == {"etapa1", "etapa2"}
    sensor = next(f for f in cuerpo if f["rango"] == "1")
    assert sensor["sensor"] and re.fullmatch(r"-?\d+\.\d{6}", sensor["aporte"]) and sensor["frase"]
    no_aplica = [f for f in cuerpo if f["diagnostico"] == "NO_APLICA"]
    assert no_aplica and all(f["rango"] == "0" and f["sensor"] == "" for f in no_aplica)
    assert cabecera[-1] == "aviso" and any(f["aviso"] == AVISO for f in cuerpo)
    datos = json.loads(archivos["explicaciones.json"])
    assert datos["aviso"] == AVISO and datos["aviso_limite"] == AVISO_LIMITE
    assert datos["por_metodo"] == {"shap": 0, "oclusion": datos["por_metodo"]["oclusion"]}
    assert all("aportes" in r for r in datos["explicaciones"])


def test_el_reporte_y_el_json_llevan_el_aviso_y_las_limitaciones(archivos):
    reporte = archivos["reporte.txt"]
    datos = json.loads(archivos["resumen.json"])
    for texto in (reporte, archivos["resumen.json"], archivos["explicaciones.json"]):
        assert AVISO in texto and AVISO_LIMITE in texto
    minuscula = reporte.lower()
    for palabra in ("pocas corridas", "sin validar", "redundantes", "causal"):
        assert palabra in minuscula, palabra
    assert datos["configuracion"]["semilla"] == 42 and datos["configuracion"]["corridas_prueba"] == [
        "R61", "R63", "R64", "R65", "R66"]
    assert {"metas", "indicadores", "alertas", "regla_atws", "limitaciones"} <= set(datos)
    assert all(m["definicion"] and "numerador" in m and "denominador" in m for m in datos["metas"].values())


def test_una_meta_no_cumplida_y_un_resultado_desfavorable_figuran_en_el_reporte():
    c = componentes_sinteticos(clasificador1=clasificador_constante([0.9, 0.05, 0.05]))
    filas = armar_linea_tiempo(c)
    explicaciones = {"registros": [], "esperados": 0, "omitidos": 0, "por_metodo": {"shap": 0, "oclusion": 0},
                     "usar_shap": False}
    reporte = construir_artefactos(c, filas, explicaciones, resumir(c, filas, explicaciones))["reporte.txt"]
    assert "0 de 4 (0 %)" in reporte and "no cumple" in reporte
    assert "conflicto" in reporte.lower() and "225" in reporte


def test_sin_shap_el_reporte_lo_declara_y_el_json_lo_indica(archivos):
    assert "SHAP no se usó" in archivos["reporte.txt"]
    configuracion = json.loads(archivos["resumen.json"])["configuracion"]
    assert configuracion["shap_disponible"] is False
    assert json.loads(archivos["explicaciones.json"])["shap_disponible"] is False


def test_solo_tiempos_csv_cambia_si_cambian_los_tiempos(entorno, archivos):
    componentes, filas, explicaciones, resumen = entorno
    otros = dataclasses.replace(componentes, tiempos=[{"etapa": "etapa1", "componente": "etapa1", "segundos": 123.456}])
    nuevos = construir_artefactos(otros, filas, explicaciones, resumen)
    distintos = [n for n in ARTEFACTOS if nuevos[n] != archivos[n]]
    assert distintos == ["tiempos.csv"]
    tiempos = _csv(nuevos["tiempos.csv"])
    assert tiempos[0] == ["etapa", "componente", "n", "mediana_s", "p95_s"] and tiempos[1][:3] == ["etapa1", "etapa1", "1"]


def test_el_reporte_dice_cuando_ninguna_corrida_tiene_alertas_y_las_columnas_no_se_pegan(archivos):
    reporte = archivos["reporte.txt"]
    assert "Ninguna corrida de prueba tiene alertas, ni estimadas ni reales" in reporte
    cabecera = next(linea for linea in reporte.splitlines() if "Familia real" in linea)
    assert "Abstenc.Error" not in cabecera and "okProc" not in cabecera and "ok" in cabecera
