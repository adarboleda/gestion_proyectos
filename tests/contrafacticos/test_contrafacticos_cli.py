"""Pruebas de integración para la CLI `explicar-contrafacticos` (T010)."""
import json

import contrafacticos.cli as cli
from contrafacticos.config import ARTEFACTOS


def test_cli_publica_artefactos_y_es_reproducible(tmp_path, monkeypatch, entorno_sintetico):
    monkeypatch.setattr(cli, "cargar_corridas", lambda origen: entorno_sintetico.corridas)
    monkeypatch.setattr(cli, "cargar_etapa1", lambda ruta: entorno_sintetico.clasificador)
    monkeypatch.setattr(cli, "inicios_evento", lambda origen, corridas: entorno_sintetico.inicios)

    out1 = tmp_path / "cf_1"
    out2 = tmp_path / "cf_2"

    c1 = cli.main(["--origen", "sintetico", "--etapa1", "mock", "--salida", str(out1), "--max-variables", "4"])
    c2 = cli.main(["--origen", "sintetico", "--etapa1", "mock", "--salida", str(out2), "--max-variables", "4"])
    assert c1 == 0 and c2 == 0

    for carpeta in (out1, out2):
        for archivo in ARTEFACTOS:
            assert (carpeta / archivo).is_file()

    j1 = json.loads((out1 / "contrafacticos.json").read_text(encoding="utf-8"))
    j2 = json.loads((out2 / "contrafacticos.json").read_text(encoding="utf-8"))
    assert j1["resumen_prueba"]["resueltos_por_k"] == j2["resumen_prueba"]["resueltos_por_k"]
    assert j1["resumen_prueba"]["cobertura_total"] == j2["resumen_prueba"]["cobertura_total"]
    assert (out1 / "contrafacticos.csv").read_text(encoding="utf-8") == (out2 / "contrafacticos.csv").read_text(encoding="utf-8")


def test_cli_codigos_error_sin_torch_y_datos(monkeypatch, tmp_path):
    monkeypatch.setattr(cli, "_torch_disponible", lambda: False)
    assert cli.main(["--salida", str(tmp_path / "x")]) == 3

    monkeypatch.setattr(cli, "_torch_disponible", lambda: True)
    monkeypatch.setattr(cli, "cargar_corridas", lambda o: (_ for _ in ()).throw(ValueError("Datos inválidos")))
    assert cli.main(["--salida", str(tmp_path / "y")]) == 1
