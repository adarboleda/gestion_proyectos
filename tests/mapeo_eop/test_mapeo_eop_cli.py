"""Comando mapeo-eop: errores de entrada (KAN-32)."""
from mapeo_eop.cli import main


def test_mapeo_eop_cli_falla_si_faltan_modelos(tmp_path):
    codigo = main([
        "--modelos", str(tmp_path / "no_existe"),
        "--origen", str(tmp_path),
        "--regla", str(tmp_path),
        "--salida", str(tmp_path / "out"),
    ])
    assert codigo == 1
    assert not (tmp_path / "out").exists()
