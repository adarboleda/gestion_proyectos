"""Tablas CSV y reporte de texto (US3, FR-011, contracts/salidas.md)."""
import csv
import io

import pytest

from busqueda_fnn.busqueda import ResultadoParticion
from busqueda_fnn.config import AVISO, Configuracion
from busqueda_fnn.metricas import comparar_con_referencia, elegir, resumir
from busqueda_fnn.reporte import (
    construir_datos,
    formatear_reporte,
    serializar_particiones_csv,
    serializar_prueba_csv,
    serializar_resumen_csv,
)

COLUMNAS_PARTICIONES = (
    "configuracion,ancho,profundidad,referencia,parametros,particion,estado,filas_plena,filas_global,"
    "mae_dnbr_plena,rmse_dnbr_plena,r2_dnbr_plena,mae_pct_plena,rmse_pct_plena,r2_pct_plena,"
    "mae_dnbr_global,rmse_dnbr_global,r2_dnbr_global,mae_pct_global,rmse_pct_global,r2_pct_global,"
    "error_combinado_plena,error_combinado_global,segundos").split(",")
COLUMNAS_RESUMEN = (
    "configuracion,ancho,profundidad,referencia,parametros,particiones_completadas,error_combinado_plena_media,"
    "error_combinado_plena_desv,error_combinado_plena_ee,error_combinado_global_media,error_combinado_global_desv,"
    "error_combinado_global_ee,mae_dnbr_plena_media,mae_pct_plena_media,mae_dnbr_global_media,mae_pct_global_media,"
    "r2_dnbr_global_media,r2_pct_global_media,dif_ref_plena,ee_dif_ref_plena,mejora_ref_plena,dif_ref_global,"
    "ee_dif_ref_global,mejora_ref_global,candidata,elegida").split(",")
COLUMNAS_PRUEBA = (
    "configuracion,parametros,filas_plena,filas_global,mae_dnbr_plena,rmse_dnbr_plena,r2_dnbr_plena,mae_pct_plena,"
    "rmse_pct_plena,r2_pct_plena,mae_dnbr_global,rmse_dnbr_global,r2_dnbr_global,mae_pct_global,rmse_pct_global,"
    "r2_pct_global,error_combinado_plena,error_combinado_global").split(",")


def leer(texto):
    lineas = texto.splitlines(keepends=True)
    assert lineas[0] == f"# aviso: {AVISO}\n"
    lector = csv.DictReader(io.StringIO("".join(lineas[1:])))
    return lector.fieldnames, list(lector)


def _resultado(conf, particion, plena, global_, estado="completado"):
    metricas = None if estado == "fallido" else {
        region: {obj: {"mae": v, "rmse": v * 1.5, "r2": 0.9} for obj in ("dnbr", "pct")}
        for region, v in (("plena", plena), ("global", global_))}
    combinado = {"plena": None, "global": None} if estado == "fallido" else {"plena": plena, "global": global_}
    return ResultadoParticion(conf, particion, estado, {"plena": 12, "global": 60}, metricas,
                              {r: {"dnbr": 1.0, "pct": 1.0} for r in ("plena", "global")}, combinado, 0.5)


@pytest.fixture
def datos():
    a, b, ref = Configuracion(32, 3), Configuracion(64, 5), Configuracion(10, 6, referencia=True)
    resultados = [_resultado(a, 0, 0.2, 1.0), _resultado(a, 1, 0.3, 1.2),
                  _resultado(b, 0, 0.1, 1.5), _resultado(b, 1, 0.1, 1.5, "fallido"),
                  _resultado(ref, 0, 0.5, 2.0), _resultado(ref, 1, 0.6, 2.2)]
    resumenes = resumir(resultados)
    eleccion = elegir(resumenes)
    finales = [_resultado(a, 99, 0.25, 1.1), _resultado(ref, 99, 0.55, 2.1)]
    configuracion = {"semilla": 42, "particiones": 2, "epocas": 1, "tasa_aprendizaje": 3e-4, "lote": 256}
    particiones = [{"indice": i, "evaluacion": ["R1"], "grupos_evaluacion": ["R1"], "entrenamiento_n": 3,
                    "filas": {"plena": 12, "global": 60}} for i in range(2)]
    return construir_datos(configuracion, {"train": 3, "val": 1, "test": 1}, particiones, resultados, resumenes,
                           eleccion, comparar_con_referencia(resumenes), ["R9"], finales)


def test_particiones_csv(datos):
    columnas, filas = leer(serializar_particiones_csv(datos))
    assert columnas == COLUMNAS_PARTICIONES
    assert len(filas) == 6
    assert filas[0]["configuracion"] == "32x3" and filas[0]["particion"] == "0" and filas[0]["estado"] == "completado"
    assert float(filas[0]["rmse_pct_global"]) == pytest.approx(1.5)


def test_resumen_csv_ordenado_con_una_elegida(datos):
    columnas, filas = leer(serializar_resumen_csv(datos))
    assert columnas == COLUMNAS_RESUMEN
    assert len(filas) == 3
    medias = [float(f["error_combinado_plena_media"]) for f in filas]
    assert medias == sorted(medias)
    assert [f["elegida"] for f in filas].count("si") == 1
    elegida = next(f for f in filas if f["elegida"] == "si")
    assert elegida["configuracion"] == "32x3" and elegida["candidata"] == "si"  # 64x5 tiene una partición fallida
    referencia = next(f for f in filas if f["referencia"] == "si")
    assert referencia["dif_ref_plena"] == ""


def test_prueba_csv(datos):
    columnas, filas = leer(serializar_prueba_csv(datos))
    assert columnas == COLUMNAS_PRUEBA
    assert [f["configuracion"] for f in filas] == ["32x3", "10x6"]


def test_fallida_en_particiones_y_reporte(datos):
    _, filas = leer(serializar_particiones_csv(datos))
    fallida = next(f for f in filas if f["configuracion"] == "64x5" and f["particion"] == "1")
    assert fallida["estado"] == "fallido" and fallida["mae_dnbr_plena"] == ""
    texto = formatear_reporte(datos)
    seccion = texto.split("CONFIGURACIONES O PARTICIONES FALLIDAS")[1]
    assert "64x5 (partición 1)" in seccion
