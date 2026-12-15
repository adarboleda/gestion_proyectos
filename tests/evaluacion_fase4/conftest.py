"""Fixtures de la evaluación integrada de la Fase 4 (016): componentes sintéticos de cinco corridas de prueba."""
import sys
from pathlib import Path

import pytest

# Los clasificadores sintéticos de 015 viven en tests/explicabilidad
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "explicabilidad"))


@pytest.fixture(scope="session")
def componentes_base():
    """Componentes sintéticos (no modificar: la línea de tiempo es costosa; use `copy` o `dataclasses.replace`)."""
    pytest.importorskip("torch")
    from ayudas_fase4 import componentes_sinteticos

    return componentes_sinteticos()


@pytest.fixture(scope="session")
def linea_base(componentes_base):
    """Línea de tiempo de los componentes base (calculada una vez)."""
    from evaluacion_fase4.linea_tiempo import armar_linea_tiempo

    return armar_linea_tiempo(componentes_base)
