"""Comando medir-latencia: errores de entrada (KAN-31)."""
from latencia_extremo.cli import main


def test_cli_falla_si_faltan_modelos(tmp_path):
    codigo = main(["--modelos", str(tmp_path / "no_existe"), "--origen", str(tmp_path), "--salida", str(tmp_path / "out")])
    assert codigo == 1
    assert not (tmp_path / "out").exists()
