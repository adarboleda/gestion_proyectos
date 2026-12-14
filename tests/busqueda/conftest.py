"""Fixtures de la búsqueda del tamaño de la FNN-SELU (012)."""
import pytest

from ayudas_busqueda import construir_sinteticas_fnn


@pytest.fixture
def sinteticas_fnn():
    """Corridas sintéticas con potencia, DNBR y PCT, nuevas en cada prueba (pueden modificarse)."""
    return construir_sinteticas_fnn()
