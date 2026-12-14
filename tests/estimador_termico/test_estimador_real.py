"""Entrenamiento corto del estimador térmico con el dataset real PWR 3L (se omite sin datos o PyTorch)."""
import hashlib
import json

import pytest

pytest.importorskip("torch")

from datos_reales import ruta_pwr3l  # noqa: E402
import estimador_termico.cli as cli  # noqa: E402

ORIGEN = ruta_pwr3l()

pytestmark = pytest.mark.skipif(not ORIGEN.is_dir(), reason="dataset PWR 3L no disponible")


def hash_origen() -> str:
    resumen = hashlib.sha256()
    for archivo in sorted(p for p in ORIGEN.rglob("*") if p.is_file()):
        resumen.update(str(archivo.relative_to(ORIGEN)).encode())
        resumen.update(archivo.read_bytes())
    return resumen.hexdigest()


def test_entrenamiento_corto_estimador_con_dataset_real(tmp_path, capsys):
    antes = hash_origen()
    salida = tmp_path / "estimador"
    assert cli.main(["--origen", str(ORIGEN), "--salida", str(salida), "--modo-dnbr", "log", "--epocas", "3"]) == 0
    capsys.readouterr()
    assert hash_origen() == antes

    modelo = json.loads((salida / "modelo.json").read_text(encoding="utf-8"))
    assert len(modelo["historial"]) >= 1
    assert all("duracion_s" in h for h in modelo["historial"])
    assert "hardware" in modelo and modelo["hardware"]["dispositivo"]

    reporte = json.loads((salida / "reporte.json").read_text(encoding="utf-8"))
    assert reporte["validacion"]["dnbr"]["valores_negativos"] == 0
    assert reporte["prueba"]["dnbr"]["valores_negativos"] == 0
