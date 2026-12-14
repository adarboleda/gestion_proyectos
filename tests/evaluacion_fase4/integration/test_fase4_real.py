"""Evaluación integrada con los datos reales de PWR 3L y los modelos guardados (016, US1 a US3).

Se omite si falta `IANUCLEAR_DATOS`, la carpeta PWR 3L o alguno de los modelos guardados de las Etapas 1 y 2
y del estimador térmico.
"""
import csv
import io
import json
import os
import time
from pathlib import Path

import pytest

pytest.importorskip("torch")

RAIZ = Path(__file__).resolve().parents[3]
DATOS = os.environ.get("IANUCLEAR_DATOS")
ORIGEN = Path(DATOS) / "PWR 3L" if DATOS else None
MODELOS = RAIZ / "modelos"

pytestmark = pytest.mark.skipif(
    not (ORIGEN and ORIGEN.is_dir()
         and all((MODELOS / m / "modelo.pt").is_file() for m in ("etapa1", "etapa2", "estimador_termico"))),
    reason="faltan IANUCLEAR_DATOS o los modelos guardados (modelos/etapa1, etapa2 y estimador_termico)",
)


@pytest.fixture(scope="module")
def ejecucion(tmp_path_factory):
    from evaluacion_fase4 import cli

    salida = tmp_path_factory.mktemp("real") / "salida"
    inicio = time.perf_counter()
    codigo = cli.main(["--origen", str(ORIGEN), "--modelos", str(MODELOS), "--salida", str(salida)])
    assert codigo == 0
    return salida, time.perf_counter() - inicio


def _filas(salida, nombre):
    return list(csv.DictReader(io.StringIO((salida / nombre).read_text(encoding="utf-8"))))


def test_hay_una_fila_por_corrida_de_prueba_y_segundo(ejecucion):
    salida, _ = ejecucion
    filas = _filas(salida, "linea_tiempo.csv")
    assert len(filas) == 13 * 300 == 3900
    assert len({f["corrida"] for f in filas}) == 13


def test_en_cada_grupo_los_indicadores_suman_exactamente_los_segundos(ejecucion):
    salida, _ = ejecucion
    grupos = _filas(salida, "resumen_familias.csv")
    assert grupos
    for g in grupos:
        assert int(g["correcto"]) + int(g["abstencion"]) + int(g["error_confianza_alta"]) == int(g["segundos"])
        assert int(g["proc_coincide"]) + int(g["proc_ninguno"]) + int(g["proc_distinto"]) == int(g["segundos"])


def test_las_metas_de_diagnostico_y_de_atws_coinciden_con_medir_tiempo_deteccion(ejecucion):
    from tiempo_deteccion.cli import medir

    salida, _ = ejecucion
    archivos, _ = medir(ORIGEN, MODELOS / "etapa1", 42)
    esperadas = json.loads(archivos["tiempos.json"])["metas"]
    metas = json.loads((salida / "resumen.json").read_text(encoding="utf-8"))["metas"]
    diagnostico, atws = esperadas["diagnostico_10s"], esperadas["atws_3s"]["solo_prueba"]
    assert (metas["diagnostico_10s"]["numerador"], metas["diagnostico_10s"]["denominador"]) == (
        diagnostico["dentro"], diagnostico["total"])
    assert (metas["atws_3s"]["numerador"], metas["atws_3s"]["denominador"]) == (atws["dentro"], atws["total"])
    assert metas["diagnostico_10s"]["coincide_con_008"] and metas["atws_3s"]["coincide_con_008"]


def test_los_valores_citados_en_las_explicaciones_coinciden_con_los_datos(ejecucion):
    from preparacion_pwr3l.config import VARIABLES_ENTRADA
    from preparacion_pwr3l.lectura import cargar_corridas

    salida, _ = ejecucion
    datos = json.loads((salida / "explicaciones.json").read_text(encoding="utf-8"))
    corridas = {c.id: c for c in cargar_corridas(ORIGEN)}
    comprobados = 0
    for r in datos["explicaciones"]:
        if r["etapa"] != "etapa1":
            continue
        for p in r["principales"]:
            serie = corridas[r["corrida"]].serie[:, VARIABLES_ENTRADA.index(p["sensor"])]
            assert p["valor_final"] == pytest.approx(float(serie[r["instante_s"]]), abs=1e-6)  # los archivos publican 6 decimales
            comprobados += 1
    assert comprobados > 0


def test_en_las_corridas_atws_no_hay_fr_s1_antes_de_la_decision_de_la_regla(ejecucion):
    salida, _ = ejecucion
    datos = json.loads((salida / "resumen.json").read_text(encoding="utf-8"))
    decisiones = {r["corrida"]: r["t_decision_atws"] for r in datos["por_corrida"]}
    revisadas = 0
    for f in _filas(salida, "linea_tiempo.csv"):
        if "FR-S.1" in f["procedimiento"]:
            assert decisiones[f["corrida"]] is not None and int(f["segundo"]) >= decisiones[f["corrida"]]
            assert f["decision_atws"] == "posible ATWS"
            revisadas += 1
    assert revisadas >= 0


def test_no_hay_alertas_en_norm_ni_antes_de_la_demanda(ejecucion):
    salida, _ = ejecucion
    resumen = json.loads((salida / "resumen.json").read_text(encoding="utf-8"))["alertas_resumen"]
    assert resumen["alertas_en_norm"] == 0 and resumen["alertas_antes_demanda"] == 0
    assert all(int(a["alertas_antes_demanda"]) == 0 for a in _filas(salida, "alertas.csv"))


def test_la_evaluacion_completa_tarda_menos_de_diez_minutos(ejecucion):
    _, segundos = ejecucion
    assert segundos < 600
