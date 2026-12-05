"""Pruebas de integración para la CLI `entrenar-estimador-termico` (T011)."""
import json

import pytest

import estimador_termico.cli as cli
from estimador_termico.config import ARTEFACTOS


def test_cli_publica_artefactos_y_es_reproducible_en_log_y_acotado(tmp_path, monkeypatch, sinteticas):
    monkeypatch.setattr(cli, "cargar_corridas", lambda origen: sinteticas.corridas)

    out1 = tmp_path / "run_log_1"
    out2 = tmp_path / "run_log_2"
    out_acotado = tmp_path / "run_acotado"

    code1 = cli.main(["--origen", "sintetico", "--salida", str(out1), "--modo-dnbr", "log", "--epocas", "3", "--semilla", "42"])
    code2 = cli.main(["--origen", "sintetico", "--salida", str(out2), "--modo-dnbr", "log", "--epocas", "3", "--semilla", "42"])
    code3 = cli.main(["--origen", "sintetico", "--salida", str(out_acotado), "--modo-dnbr", "acotado", "--epocas", "3", "--semilla", "42"])

    assert code1 == 0 and code2 == 0 and code3 == 0

    for carpeta in (out1, out2, out_acotado):
        for nombre in ARTEFACTOS:
            assert (carpeta / nombre).is_file()

    rep1 = json.loads((out1 / "reporte.json").read_text(encoding="utf-8"))
    rep2 = json.loads((out2 / "reporte.json").read_text(encoding="utf-8"))
    rep_ac = json.loads((out_acotado / "reporte.json").read_text(encoding="utf-8"))

    # Reproducibilidad exacta en métricas con la misma semilla (sin comparar duracion_s wall-clock)
    assert rep1["prueba"]["dnbr"] == rep2["prueba"]["dnbr"]
    assert rep1["prueba"]["pct"] == rep2["prueba"]["pct"]
    assert rep1["entrenamiento"]["mejor_epoca"] == rep2["entrenamiento"]["mejor_epoca"]
    assert rep1["prueba"]["dnbr"]["valores_negativos"] == 0
    assert rep1["validacion"]["dnbr"]["valores_negativos"] == 0
    assert rep_ac["prueba"]["dnbr"]["valores_negativos"] == 0
    assert rep_ac["modo_dnbr"] == "acotado"
    assert "hardware" in rep1 and "dispositivo" in rep1["hardware"]

    mod1 = json.loads((out1 / "modelo.json").read_text(encoding="utf-8"))
    assert len(mod1["historial"]) >= 1
    assert all("duracion_s" in h for h in mod1["historial"])


def test_cli_codigos_error_sin_torch_y_error_datos(monkeypatch, tmp_path):
    monkeypatch.setattr(cli, "_torch_disponible", lambda: False)
    assert cli.main(["--salida", str(tmp_path / "x")]) == 3

    monkeypatch.setattr(cli, "_torch_disponible", lambda: True)
    monkeypatch.setattr(cli, "cargar_corridas", lambda o: (_ for _ in ()).throw(ValueError("Fallo simulado")))
    assert cli.main(["--salida", str(tmp_path / "y")]) == 1
