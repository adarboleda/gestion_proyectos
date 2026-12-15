"""Pruebas unitarias para evaluación en conjunto de prueba y reportes JSON/TXT/CSV (T007)."""
import csv
import io
import json

import numpy as np

from clasificador_etapa1.config import FAMILIAS
from contrafacticos.evaluacion import evaluar_prueba
from contrafacticos.motor import MotorContrafactico
from contrafacticos.perfiles import construir_perfiles
from contrafacticos.reporte import construir_reporte_json, formatear_csv, formatear_reporte_texto
from preparacion_pwr3l.config import VARIABLES_ENTRADA
from tests.contrafacticos.conftest import COL, crear_clasificador_aditivo


def test_evaluar_prueba_compara_k2_vs_mas_de_2_y_reporta_artefactos(entorno_sintetico):
    # Modelo lineal donde algunas corridas LOCA requieren k=3 (PWNT, TAVG, PSGA) para pasar a TRANS
    # y NORM cambia con k=1 (P) hacia LOCA.
    tmp_clf = crear_clasificador_aditivo(
        entorno_sintetico.reparto.corridas,
        np.zeros((3, len(VARIABLES_ENTRADA)), dtype=np.float32),
        np.zeros(3, dtype=np.float32),
    )
    perfiles = construir_perfiles(entorno_sintetico.corridas, tmp_clf.configuracion, entorno_sintetico.inicios)

    pesos = np.zeros((3, len(VARIABLES_ENTRADA)), dtype=np.float32)
    pesos[FAMILIAS.index("LOCA"), COL["P"]] = -3.0
    pesos[FAMILIAS.index("NORM"), COL["P"]] = 3.0
    pesos[FAMILIAS.index("TRANS"), COL["PWNT"]] = 2.0
    pesos[FAMILIAS.index("TRANS"), COL["TAVG"]] = 2.0
    pesos[FAMILIAS.index("TRANS"), COL["PSGA"]] = 2.0
    sesgos = np.array([0.0, 0.2, -3.5], dtype=np.float32)

    clf = crear_clasificador_aditivo(entorno_sintetico.reparto.corridas, pesos, sesgos)
    motor = MotorContrafactico(clf, perfiles, max_variables=5, alpha_step=0.2)

    corridas_test = entorno_sintetico.reparto.corridas["test"]
    atws_mapa = {c.id: (c.clase == "ATWS") for c in corridas_test}

    eval_res = evaluar_prueba(
        corridas_test,
        entorno_sintetico.inicios,
        motor,
        atws_por_corrida=atws_mapa,
    )
    resumen = eval_res["resumen_prueba"]
    assert resumen["total_instantes"] == len(eval_res["resultados"]) > 0
    assert 0.0 <= resumen["cobertura_hasta_2_variables"] <= resumen["cobertura_con_mas_de_2_variables"] <= 1.0
    assert "ganancia_mas_de_2_variables" in resumen
    assert "resueltos_por_k" in resumen
    assert resumen["latencia_ms"]["mediana"] >= 0.0
    assert resumen["latencia_ms"]["p95"] >= resumen["latencia_ms"]["mediana"]

    rep_json = construir_reporte_json(
        configuracion={"etapa1": "modelos/etapa1", "max_variables": 5, "alpha_step": 0.2},
        perfiles=perfiles,
        evaluacion=eval_res,
    )
    assert "consultiva" in rep_json["aviso"].lower()
    json.dumps(rep_json)  # 100 % serializable

    txt = formatear_reporte_texto(rep_json)
    assert "EXPLICACIONES CONTRAFÁCTICAS" in txt
    assert "Cobertura con hasta 2 variables" in txt
    assert "Cobertura con más de 2 variables" in txt

    csv_txt = formatear_csv(eval_res["resultados"])
    filas = list(csv.DictReader(io.StringIO(csv_txt)))
    assert len(filas) == resumen["total_instantes"]
    assert "procedimiento_original" in filas[0]
    assert "procedimiento_contrafactual" in filas[0]
    assert "num_variables" in filas[0]
