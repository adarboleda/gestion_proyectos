"""Prueba de integración de la consola bilingüe sobre el dataset real PWR 3L."""
import hashlib
import json

import pytest

pytest.importorskip("torch")

from datos_reales import RAIZ_REPOSITORIO, ruta_pwr3l  # noqa: E402
from preparacion_pwr3l.config import PASOS  # noqa: E402
import consola_operador.cli as cli  # noqa: E402

ORIGEN = ruta_pwr3l()
MODELO_ETAPA1 = RAIZ_REPOSITORIO / "modelos" / "etapa1"
MODELO_ETAPA2 = RAIZ_REPOSITORIO / "modelos" / "etapa2"
MODELO_ESTIMADOR = RAIZ_REPOSITORIO / "modelos" / "estimador_termico"

pytestmark = pytest.mark.skipif(
    not ORIGEN.is_dir()
    or not (MODELO_ETAPA1 / "modelo.pt").is_file()
    or not (MODELO_ESTIMADOR / "modelo.pt").is_file(),
    reason="dataset PWR 3L o modelos requeridos (etapa1/estimador_termico) no disponibles",
)


def _hash_origen() -> str:
    resumen = hashlib.sha256()
    for archivo in sorted(p for p in ORIGEN.rglob("*") if p.is_file()):
        resumen.update(str(archivo.relative_to(ORIGEN)).encode())
        resumen.update(archivo.read_bytes())
    return resumen.hexdigest()


def test_construir_consola_con_dataset_real(tmp_path, capsys):
    antes = _hash_origen()
    salida = tmp_path / "consola_real"
    args = [
        "--origen",
        str(ORIGEN),
        "--etapa1",
        str(MODELO_ETAPA1),
        "--estimador",
        str(MODELO_ESTIMADOR),
        "--salida",
        str(salida),
        "--max-variables",
        "4",
    ]
    if (MODELO_ETAPA2 / "modelo.pt").is_file():
        args.extend(["--etapa2", str(MODELO_ETAPA2)])

    codigo = cli.main(args)
    capsys.readouterr()
    assert codigo == 0
    assert _hash_origen() == antes

    html_path = salida / "consola_operador.html"
    json_path = salida / "datos_consola.json"
    assert html_path.is_file()
    assert json_path.is_file()

    html = html_path.read_text(encoding="utf-8")
    assert '<script id="console-data" type="application/json">' in html
    assert 'id="lang-btn"' in html

    datos = json.loads(json_path.read_text(encoding="utf-8"))
    assert set(datos["i18n"]["es"].keys()) == set(datos["i18n"]["en"].keys())
    assert datos["meta"]["total_corridas"] > 0
    assert len(datos["corridas"]) == datos["meta"]["total_corridas"]

    for c in datos["corridas"]:
        assert len(c["tiempo"]) == PASOS
        assert len(c["dnbr"]["estimado"]) == PASOS
        assert len(c["pct"]["estimado"]) == PASOS
        assert all(v > 0.0 for v in c["dnbr"]["estimado"])
        assert all(v >= 0.0 for v in c["pct"]["estimado"])
        assert len(c["explicaciones"]) >= 1
