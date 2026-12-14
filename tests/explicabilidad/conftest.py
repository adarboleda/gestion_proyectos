"""Fixtures de la explicabilidad local con SHAP y oclusión (015)."""
import numpy as np
import pytest


@pytest.fixture(scope="session")
def clf1():
    pytest.importorskip("torch")
    from ayudas_explicabilidad import clasificador_etapa1

    return clasificador_etapa1()


@pytest.fixture(scope="session")
def clf2():
    pytest.importorskip("torch")
    from ayudas_explicabilidad import clasificador_etapa2

    return clasificador_etapa2()


@pytest.fixture
def ref1():
    """Referencia de la Etapa 1 hecha a mano: todos los sensores en cero (el escalador es la identidad)."""
    from explicabilidad.referencia import Referencia
    from preparacion_pwr3l.config import VARIABLES_ENTRADA

    return Referencia("etapa1", tuple(VARIABLES_ENTRADA), np.zeros(26), np.zeros(26), [])


@pytest.fixture
def ref2():
    from explicabilidad.referencia import Referencia

    return Referencia("etapa2", ("PWR", "PWNT"), np.zeros(2), np.zeros(2), [])
