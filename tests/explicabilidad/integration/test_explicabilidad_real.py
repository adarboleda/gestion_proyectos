"""Explicaciones con los datos reales de PWR 3L y los modelos guardados de 005 y 009 (015).

Se omite si falta `IANUCLEAR_DATOS`, la carpeta PWR 3L o los modelos guardados.
"""
import json
import os
from pathlib import Path

import pytest

pytest.importorskip("torch")

RAIZ = Path(__file__).resolve().parents[3]
DATOS = os.environ.get("IANUCLEAR_DATOS")
ORIGEN = Path(DATOS) / "PWR 3L" if DATOS else None
ETAPA1, ETAPA2 = RAIZ / "modelos" / "etapa1", RAIZ / "modelos" / "etapa2"

pytestmark = pytest.mark.skipif(
    not (ORIGEN and ORIGEN.is_dir() and (ETAPA1 / "modelo.pt").is_file() and (ETAPA2 / "modelo.pt").is_file()),
    reason="faltan IANUCLEAR_DATOS o los modelos guardados de las Etapas 1 y 2 (modelos/etapa1, modelos/etapa2)",
)


@pytest.fixture(scope="module")
def ejecucion(tmp_path_factory):
    from explicabilidad import cli

    salida = tmp_path_factory.mktemp("real") / "salida"
    codigo = cli.main(["--origen", str(ORIGEN), "--etapa1", str(ETAPA1), "--etapa2", str(ETAPA2),
                       "--salida", str(salida)])
    assert codigo == 0
    return salida


def test_todos_los_diagnosticos_de_prueba_tienen_explicacion_y_aditividad(ejecucion):
    datos = json.loads((ejecucion / "explicabilidad.json").read_text(encoding="utf-8"))
    registros = datos["registros"]
    assert registros and datos["diagnosticos"] > 0
    for r in registros:
        assert r["aportes"] and (r["principales"] or r["sin_destacado"])
        if r["metodo"] == "shap":
            assert sum(r["aportes"].values()) + r["valor_base"] == pytest.approx(r["probabilidad"], abs=1e-4)


def test_los_valores_citados_coinciden_con_los_datos(ejecucion):
    from preparacion_pwr3l.config import VARIABLES_ENTRADA
    from preparacion_pwr3l.lectura import cargar_corridas

    datos = json.loads((ejecucion / "explicabilidad.json").read_text(encoding="utf-8"))
    corridas = {c.id: c for c in cargar_corridas(ORIGEN)}
    comprobados = 0
    for r in datos["registros"]:
        if r["etapa"] != "etapa1":
            continue
        for p in r["principales"]:
            serie = corridas[r["corrida"]].serie[:, VARIABLES_ENTRADA.index(p["sensor"])]
            assert p["valor_final"] == pytest.approx(float(serie[r["instante_s"]]), abs=1e-9)
            comprobados += 1
    assert comprobados > 0
