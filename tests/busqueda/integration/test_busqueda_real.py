"""Búsqueda con el dataset real de PWR 3L (se omite sin datos o sin PyTorch; 2 épocas para acotar el tiempo)."""
import csv
import hashlib
import io
import json

import pytest

pytest.importorskip("torch")

from datos_reales import ruta_pwr3l  # noqa: E402

import busqueda_fnn.cli as cli  # noqa: E402
from preparacion_pwr3l.grupos import formar_grupos  # noqa: E402
from preparacion_pwr3l.lectura import cargar_corridas  # noqa: E402
from preparacion_pwr3l.particion import repartir  # noqa: E402

ORIGEN = ruta_pwr3l()

pytestmark = pytest.mark.skipif(not ORIGEN.is_dir(), reason="dataset PWR 3L no disponible")


def hash_origen() -> str:
    resumen = hashlib.sha256()
    for archivo in sorted(p for p in ORIGEN.rglob("*") if p.is_file()):
        resumen.update(str(archivo.relative_to(ORIGEN)).encode())
        resumen.update(archivo.read_bytes())
    return resumen.hexdigest()


def filas_csv(ruta):
    lineas = ruta.read_text(encoding="utf-8").splitlines(keepends=True)
    return list(csv.DictReader(io.StringIO("".join(lineas[1:]))))


def test_busqueda_con_el_dataset_real(tmp_path, capsys):
    antes = hash_origen()
    salida = tmp_path / "busqueda"
    assert cli.main(["--origen", str(ORIGEN), "--salida", str(salida), "--epocas", "2"]) == 0
    capsys.readouterr()
    assert hash_origen() == antes

    datos = json.loads((salida / "busqueda.json").read_text(encoding="utf-8"))
    assert datos["datos"]["corridas"] == {"train": 63, "val": 15, "test": 13}
    assert len(filas_csv(salida / "particiones.csv")) == 13 * 5
    assert len(filas_csv(salida / "resumen.csv")) == 13

    reparto = repartir(formar_grupos(cargar_corridas(ORIGEN)), 42)
    prueba = {c.id for c in reparto.corridas["test"]}
    grupo_de = {c.id: g.clave for g in reparto.grupos for c in g.corridas}
    vistos = {}
    for particion in datos["datos"]["particiones"]:
        assert not set(particion["evaluacion"]) & prueba
        for rid in particion["evaluacion"]:
            assert vistos.setdefault(grupo_de[rid], particion["indice"]) == particion["indice"]
    assert sum(len(p["evaluacion"]) for p in datos["datos"]["particiones"]) == 78
    assert sorted(datos["prueba"]["corridas"]) == sorted(prueba)
