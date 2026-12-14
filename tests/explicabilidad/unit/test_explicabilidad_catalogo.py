"""Catálogo de sensores con unidades y ruido documentados (015)."""
import pytest

from explicabilidad.catalogo import SENSORES, ruido, sensor
from preparacion_pwr3l.config import VARIABLES_ENTRADA


def test_las_26_variables_coinciden_en_nombre_y_orden():
    assert [v for v in SENSORES if v != "PWR"] == list(VARIABLES_ENTRADA)
    assert "PWR" in SENSORES


@pytest.mark.parametrize("variable,unidad", [
    ("P", "bar"), ("PSGA", "bar"), ("PRB", "bar"), ("TAVG", "°C"), ("TRB", "°C"),
    ("WRCA", "t/h"), ("WFWB", "t/h"), ("WECS", "t/h"), ("LVPZ", "%"), ("PWNT", "%"),
    ("TBLD", "%"), ("LVCR", "m"), ("RM1", "PCTRAN"), ("PWR", "%"),
])
def test_unidades_fijadas_por_el_catalogo(variable, unidad):
    assert sensor(variable).unidad == unidad


def test_ruido_documentado_y_ruido_relativo_de_rm1():
    assert ruido("P") == pytest.approx(0.4)
    assert ruido("LVCR") == pytest.approx(0.08)
    assert ruido("WRCA") == pytest.approx(311.5)
    assert ruido("RM1", referencia=0.0011) == pytest.approx(0.05 * 0.0011)
    assert ruido("RM1", referencia=-0.0020) == pytest.approx(0.05 * 0.0020)


def test_pwr_no_tiene_ruido_documentado():
    assert ruido("PWR") is None


def test_cada_sensor_tiene_nombre_en_espanol_y_decimales():
    for variable, s in SENSORES.items():
        assert s.nombre and s.nombre[0].isupper(), variable
        assert isinstance(s.decimales, int) and s.decimales >= 0


def test_variable_desconocida_se_rechaza():
    with pytest.raises(KeyError):
        sensor("XYZ")
