"""Pruebas de integración para CLI `construir-consola` (T009)."""
import json

import consola_operador.cli as cli
from consola_operador.config import ARTEFACTOS


def test_cli_construir_consola_publica_y_es_determinista(tmp_path, monkeypatch, entorno_consola):
    monkeypatch.setattr(cli, "cargar_corridas", lambda origen: entorno_consola.corridas)
    monkeypatch.setattr(cli, "inicios_evento", lambda origen, corridas: entorno_consola.inicios)
    monkeypatch.setattr(cli, "cargar_etapa1", lambda ruta: entorno_consola.etapa1)
    monkeypatch.setattr(cli, "cargar_estimador", lambda ruta: entorno_consola.estimador)
    monkeypatch.setattr(cli, "cargar_etapa2_opcional", lambda ruta: None)

    out1 = tmp_path / "consola_1"
    out2 = tmp_path / "consola_2"

    c1 = cli.main(["--origen", "mock", "--etapa1", "m1", "--estimador", "mt", "--salida", str(out1), "--max-variables", "3"])
    c2 = cli.main(["--origen", "mock", "--etapa1", "m1", "--estimador", "mt", "--salida", str(out2), "--max-variables", "3"])
    assert c1 == 0 and c2 == 0

    for carpeta in (out1, out2):
        for archivo in ARTEFACTOS:
            assert (carpeta / archivo).is_file()

    j1 = (out1 / "datos_consola.json").read_text(encoding="utf-8")
    j2 = (out2 / "datos_consola.json").read_text(encoding="utf-8")
    assert j1 == j2
    data = json.loads(j1)
    assert data["meta"]["total_corridas"] == len(entorno_consola.etapa1.configuracion["corridas"]["test"])


def test_cli_codigos_error_sin_torch_y_error_datos(monkeypatch, tmp_path):
    monkeypatch.setattr(cli, "_torch_disponible", lambda: False)
    assert cli.main(["--salida", str(tmp_path / "x")]) == 3

    monkeypatch.setattr(cli, "_torch_disponible", lambda: True)
    monkeypatch.setattr(cli, "cargar_corridas", lambda o: (_ for _ in ()).throw(ValueError("Origen inválido")))
    assert cli.main(["--salida", str(tmp_path / "y")]) == 1
