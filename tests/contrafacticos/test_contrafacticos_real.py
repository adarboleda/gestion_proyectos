"""Prueba de integración contrafáctica sobre el dataset real PWR 3L (se omite si faltan datos o modelo)."""
import hashlib
import json
from pathlib import Path

import pytest

pytest.importorskip("torch")

from datos_reales import RAIZ_REPOSITORIO, ruta_pwr3l  # noqa: E402
import contrafacticos.cli as cli  # noqa: E402

ORIGEN = ruta_pwr3l()
MODELO_ETAPA1 = RAIZ_REPOSITORIO / "modelos" / "etapa1"

pytestmark = pytest.mark.skipif(
    not ORIGEN.is_dir() or not (MODELO_ETAPA1 / "modelo.pt").is_file(),
    reason="dataset PWR 3L o modelo Etapa 1 guardado no disponible",
)


def _hash_origen() -> str:
    resumen = hashlib.sha256()
    for archivo in sorted(p for p in ORIGEN.rglob("*") if p.is_file()):
        resumen.update(str(archivo.relative_to(ORIGEN)).encode())
        resumen.update(archivo.read_bytes())
    return resumen.hexdigest()


def test_explicar_contrafacticos_con_dataset_real(tmp_path, capsys):
    antes = _hash_origen()
    salida = tmp_path / "contrafacticos"
    codigo = cli.main(
        [
            "--origen",
            str(ORIGEN),
            "--etapa1",
            str(MODELO_ETAPA1),
            "--salida",
            str(salida),
            "--max-variables",
            "5",
        ]
    )
    capsys.readouterr()
    assert codigo == 0
    assert _hash_origen() == antes

    reporte = json.loads((salida / "contrafacticos.json").read_text(encoding="utf-8"))
    resumen = reporte["resumen_prueba"]
    assert resumen["total_instantes"] > 0
    for r in reporte["resultados"]:
        if r["encontrado"]:
            assert r["verificado"] is True
            assert 1 <= r["num_variables"] <= 5
