"""Corridas sintéticas con potencia, DNBR y PCT para las pruebas de la búsqueda FNN-SELU (012).

Parten de las corridas de `tests/etapa1/conftest.py` (estado estable con ruido y señal de familia desde
su inicio) y les dan una potencia, un DNBR y una PCT plausibles: plena potencia (100 %) hasta el inicio
del evento y caída después; DNBR ≈ 2,3 a plena potencia que sube tras la caída (supera 5, para probar el
acotado); PCT ≈ 549 °C que depende de la temperatura media.
"""
import importlib.util
from pathlib import Path

import numpy as np

from preparacion_pwr3l.config import PASOS, VARIABLES

RAIZ_PRUEBAS = Path(__file__).resolve().parents[1]
COL = {v: i for i, v in enumerate(VARIABLES)}


def cargar_sinteticas_etapa1():
    """`construir_sinteticas` de `tests/etapa1/conftest.py`, cargado por ruta (no es un paquete)."""
    ruta = RAIZ_PRUEBAS / "etapa1" / "conftest.py"
    especificacion = importlib.util.spec_from_file_location("sinteticas_etapa1_busqueda", ruta)
    modulo = importlib.util.module_from_spec(especificacion)
    especificacion.loader.exec_module(modulo)
    return modulo


def dar_margen(corrida, inicio, semilla: int) -> None:
    """Sustituye PWNT, DNBR y TPCT de la serie de `corrida` (in situ)."""
    generador = np.random.default_rng(semilla)
    t = np.arange(PASOS, dtype=float)
    serie = corrida.serie.copy()
    if inicio is None:
        potencia = np.full(PASOS, 100.0)
    else:
        caida = np.clip((t - inicio - 3.0) / 10.0, 0.0, 1.0)  # 3 s a plena potencia y caída en 10 s
        potencia = 100.0 - 95.0 * caida
    potencia = potencia + 0.05 * generador.standard_normal(PASOS)
    serie[:, COL["PWNT"]] = potencia
    tavg = serie[:, COL["TAVG"]]
    serie[:, COL["DNBR"]] = 2.3 + 0.2 * (1.0 - tavg) + 0.15 * (100.0 - potencia) + 0.01 * generador.standard_normal(PASOS)
    serie[:, COL["TPCT"]] = 549.0 + 40.0 * (tavg - 1.0) - 2.0 * (100.0 - potencia) + 0.5 * generador.standard_normal(PASOS)
    corrida.serie = serie


def construir_sinteticas_fnn(semilla: int = 0):
    """Corridas sintéticas (las 50 de 005) con margen térmico; devuelve la lista de corridas."""
    modulo = cargar_sinteticas_etapa1()
    corridas, inicios = modulo.construir_sinteticas(semilla)
    for corrida in corridas:
        dar_margen(corrida, inicios[corrida.id], int(corrida.id[1:]))
    return corridas
