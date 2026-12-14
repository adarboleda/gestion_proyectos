"""Corridas PWR 3L sintéticas para las pruebas del estimador térmico FNN-SELU (012)."""
from types import SimpleNamespace

import numpy as np
import pytest

from preparacion_pwr3l.config import PASOS, VARIABLES
from preparacion_pwr3l.descubrimiento import GEMELA_DE, Corrida

COL = {v: i for i, v in enumerate(VARIABLES)}
GEMELAS = [
    ("R21", "R59"),
    ("R22", "R60"),
    ("R23", "R61"),
    ("R24", "R62"),
]


def serie_termica_sintetica(clase: str, inicio, semilla: int) -> np.ndarray:
    """Genera una serie (300, 33) donde DNBR y TPCT dependen causalmente de las entradas."""
    rng = np.random.default_rng(semilla)
    serie = np.zeros((PASOS, len(VARIABLES)), dtype=np.float64)
    # Condiciones iniciales tipo planta PWR 3L
    serie[:, : COL["DNBR"]] = 100.0 + 0.05 * rng.standard_normal((PASOS, COL["DNBR"]))
    serie[:, COL["P"]] = 155.0 + 0.05 * rng.standard_normal(PASOS)
    serie[:, COL["TAVG"]] = 305.0 + 0.05 * rng.standard_normal(PASOS)
    serie[:, COL["PWNT"]] = 100.0 + 0.05 * rng.standard_normal(PASOS)

    t = np.arange(PASOS, dtype=np.float64)
    if inicio is not None:
        activo = t >= float(inicio)
        trans = np.maximum(0.0, t - float(inicio))
        if clase in ("LOCA", "LOCAC"):
            factor = 1.0 if clase == "LOCA" else 0.85
            serie[activo, COL["P"]] -= 0.25 * factor * trans[activo]
            serie[activo, COL["TAVG"]] -= 0.12 * trans[activo]
            serie[activo, COL["PWNT"]] -= 0.30 * trans[activo]
        elif clase in ("ATWS", "TRIP_OK"):
            serie[activo, COL["TAVG"]] += 0.15 * trans[activo]
            serie[activo, COL["PWNT"]] += 0.10 * trans[activo]

    # Objetivos físicos derivados causalmente (DNBR en [1.7, ~600], TPCT en [220, 560])
    dp = serie[:, COL["P"]] - serie[0, COL["P"]]
    dt = serie[:, COL["TAVG"]] - serie[0, COL["TAVG"]]
    dpw = serie[:, COL["PWNT"]] - serie[0, COL["PWNT"]]

    # En transitorios con caída de PWNT el DNBR crece post-scram; al principio se acerca a 1.8-2.4
    log_dnbr = np.clip(0.85 - 0.05 * dp - 0.12 * dpw, 0.52, 6.2)
    dnbr = np.exp(log_dnbr)
    tpct = np.clip(330.0 + 3.2 * dt - 1.5 * dp + 0.2 * np.abs(dpw), 150.0, 580.0)

    serie[:, COL["DNBR"]] = dnbr
    serie[:, COL["TPCT"]] = tpct
    return serie


def corrida_sintetica(rid: str, clase: str, inicio, semilla: int, area=None) -> Corrida:
    corrida = Corrida(rid, clase, "auto", f"auto/{rid}_{clase}/plotdata.csv", area=area, estado="usable")
    corrida.gemela = GEMELA_DE.get(rid)
    corrida.filas = PASOS
    corrida.paso_segundos = 1
    corrida.serie = serie_termica_sintetica(clase, inicio, semilla)
    return corrida


def construir_sinteticas():
    rng = np.random.default_rng(42)
    corridas = []
    # NORM (suficiente para repartir en train, val y test)
    for n in range(31, 35):
        corridas.append(corrida_sintetica(f"R{n}", "NORM", None, n))
    # LOCA / LOCAC pareadas por área
    numero = 200
    for area in (2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000):
        for clase in ("LOCA", "LOCAC"):
            inicio = float(rng.integers(10, 45))
            corridas.append(corrida_sintetica(f"R{numero}", clase, inicio, numero, area=area))
            numero += 1
    # Gemelas ATWS / TRIP_OK
    for atws, trip in GEMELAS:
        inicio = float(rng.integers(10, 45))
        corridas.append(corrida_sintetica(atws, "ATWS", inicio, int(atws[1:])))
        corridas.append(corrida_sintetica(trip, "TRIP_OK", inicio, int(trip[1:])))
    return corridas


@pytest.fixture
def sinteticas():
    return SimpleNamespace(corridas=construir_sinteticas())
