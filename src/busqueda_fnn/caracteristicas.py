"""Entradas causales, objetivos y región de plena potencia de cada corrida (research.md R1, FR-003, FR-006).

En cada segundo t, las entradas usan solo las 26 variables medibles hasta t: su diferencia con el valor
inicial y la media, el máximo, el mínimo y la desviación acumulados de esa diferencia en [0, t].
"""
from typing import List, Tuple

import numpy as np

from busqueda_fnn.config import LIMITES_DNBR, UMBRAL_PLENA
from preparacion_pwr3l.config import VARIABLES, VARIABLES_ENTRADA

_COLUMNA = {v: i for i, v in enumerate(VARIABLES)}
_ENTRADAS = [_COLUMNA[v] for v in VARIABLES_ENTRADA]


def entradas(corrida) -> np.ndarray:
    """Arreglo (pasos, 130): bloques [Δ, media, máximo, mínimo, desviación] de las variables medibles."""
    x = np.asarray(corrida.serie, dtype=float)[:, _ENTRADAS]
    delta = x - x[0]
    cuenta = np.arange(1, len(delta) + 1, dtype=float)[:, None]
    media = np.cumsum(delta, axis=0) / cuenta
    varianza = np.maximum(np.cumsum(delta ** 2, axis=0) / cuenta - media ** 2, 0.0)
    maximo = np.maximum.accumulate(delta, axis=0)
    minimo = np.minimum.accumulate(delta, axis=0)
    return np.hstack([delta, media, maximo, minimo, np.sqrt(varianza)])


def objetivos(corrida) -> np.ndarray:
    """Arreglo (pasos, 2): DNBR acotado a [1, 5] y PCT (TPCT) en °C."""
    serie = np.asarray(corrida.serie, dtype=float)
    dnbr = np.clip(serie[:, _COLUMNA["DNBR"]], *LIMITES_DNBR)
    return np.stack([dnbr, serie[:, _COLUMNA["TPCT"]]], axis=1)


def plena_potencia(corrida) -> np.ndarray:
    """Segundos con potencia (PWNT) de al menos el 98 % de la inicial de la corrida."""
    potencia = np.asarray(corrida.serie, dtype=float)[:, _COLUMNA["PWNT"]]
    return potencia >= UMBRAL_PLENA * potencia[0]


def apilar(corridas: List) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Entradas, objetivos y máscara de plena potencia de todas las corridas, en su orden."""
    x = np.vstack([entradas(c) for c in corridas])
    y = np.vstack([objetivos(c) for c in corridas])
    m = np.concatenate([plena_potencia(c) for c in corridas])
    return x, y, m
