"""Entradas causales, objetivos y región de plena potencia (US1, FR-003, FR-006)."""
import numpy as np
import pytest

from ayudas_busqueda import COL
from busqueda_fnn.caracteristicas import apilar, entradas, objetivos, plena_potencia
from preparacion_pwr3l.config import PASOS, VARIABLES_ENTRADA, VARIABLES_MARGEN

N = len(VARIABLES_ENTRADA)


def test_forma_y_delta_inicial(sinteticas_fnn):
    x = entradas(sinteticas_fnn[20])
    assert x.shape == (PASOS, 5 * N)
    np.testing.assert_array_equal(x[0, :N], 0.0)


def test_es_causal(sinteticas_fnn):
    corrida = sinteticas_fnn[20]
    antes = entradas(corrida)
    corrida.serie = corrida.serie.copy()
    corrida.serie[151:] += 3.0
    despues = entradas(corrida)
    np.testing.assert_array_equal(antes[:151], despues[:151])
    assert not np.array_equal(antes[151:], despues[151:])


def test_acumulados_coinciden_con_el_calculo_directo(sinteticas_fnn):
    corrida = sinteticas_fnn[25]
    x = entradas(corrida)
    columnas = [COL[v] for v in VARIABLES_ENTRADA]
    delta = corrida.serie[:, columnas] - corrida.serie[0, columnas]
    for t in (0, 1, 17, 120, PASOS - 1):
        tramo = delta[: t + 1]
        np.testing.assert_allclose(x[t, :N], delta[t], atol=1e-9)
        np.testing.assert_allclose(x[t, N:2 * N], tramo.mean(axis=0), atol=1e-9)
        np.testing.assert_allclose(x[t, 2 * N:3 * N], tramo.max(axis=0), atol=1e-9)
        np.testing.assert_allclose(x[t, 3 * N:4 * N], tramo.min(axis=0), atol=1e-9)
        np.testing.assert_allclose(x[t, 4 * N:], tramo.std(axis=0), atol=1e-6)


def test_no_usa_variables_de_margen(sinteticas_fnn):
    corrida = sinteticas_fnn[30]
    antes = entradas(corrida)
    corrida.serie = corrida.serie.copy()
    for variable in VARIABLES_MARGEN:
        corrida.serie[:, COL[variable]] *= 7.0
    np.testing.assert_array_equal(antes, entradas(corrida))


def test_objetivos_acotan_el_dnbr(sinteticas_fnn):
    corrida = sinteticas_fnn[20]
    corrida.serie[0, COL["DNBR"]] = 0.4
    y = objetivos(corrida)
    assert y.shape == (PASOS, 2)
    assert y[:, 0].min() >= 1.0 and y[:, 0].max() <= 5.0
    assert y[0, 0] == 1.0 and y[-1, 0] == 5.0  # el DNBR sintético supera 5 tras la caída
    np.testing.assert_array_equal(y[:, 1], corrida.serie[:, COL["TPCT"]])


@pytest.mark.parametrize("valor, dentro", [(97.9, False), (98.0, True), (100.0, True), (40.0, False)])
def test_region_de_plena_potencia(sinteticas_fnn, valor, dentro):
    corrida = sinteticas_fnn[0]
    corrida.serie[0, COL["PWNT"]] = 100.0
    corrida.serie[5, COL["PWNT"]] = valor
    assert bool(plena_potencia(corrida)[5]) is dentro
    assert plena_potencia(corrida)[0]


def test_apilar(sinteticas_fnn):
    x, y, m = apilar(sinteticas_fnn[:3])
    assert x.shape == (3 * PASOS, 5 * N) and y.shape == (3 * PASOS, 2) and m.shape == (3 * PASOS,)
    np.testing.assert_array_equal(x[PASOS:2 * PASOS], entradas(sinteticas_fnn[1]))
