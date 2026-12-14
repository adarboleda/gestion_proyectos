"""Atribución de un diagnóstico a sus sensores: SHAP (principal) y oclusión (respaldo) (015).

Ambos métodos trabajan sobre el mismo juego (`juego.Juego`) y devuelven aportes firmados en
probabilidad: positivo = el sensor empuja hacia la clase explicada. Para SHAP, la suma de aportes más el
valor base es igual a la probabilidad con la ventana real.
"""
from typing import Dict

import numpy as np

from explicabilidad.config import NSAMPLES, SEMILLA


class ShapNoDisponible(RuntimeError):
    """La biblioteca SHAP no está instalada."""


def ordenar(aportes) -> np.ndarray:
    """Índices de mayor a menor aporte (estable ante empates)."""
    return np.argsort(-np.asarray(aportes, dtype=np.float64), kind="stable")


def aportes_oclusion(juego) -> np.ndarray:
    """Aporte de cada sensor = probabilidad con la ventana real − probabilidad sin ese sensor."""
    m = juego.jugadores_n
    z = np.ones((m, m))
    z[np.arange(m), np.arange(m)] = 0.0
    return juego.probabilidad - juego.valor(z)


def aportes_shap(juego, semilla: int = SEMILLA, nsamples: int = NSAMPLES) -> np.ndarray:
    """Aportes SHAP (KernelExplainer) de cada sensor, deterministas para una semilla dada.

    Lanza `RuntimeError` si la biblioteca no está instalada. El estado del generador aleatorio global
    se restablece al terminar.
    """
    try:
        import shap
    except ImportError as error:
        raise ShapNoDisponible("SHAP no está instalado: pip install -e \".[explicabilidad]\"") from error
    m = juego.jugadores_n
    estado = np.random.get_state()
    try:
        np.random.seed(semilla)
        explicador = shap.KernelExplainer(lambda z: juego.valor(z), np.zeros((1, m)))
        phi = explicador.shap_values(np.ones((1, m)), nsamples=nsamples, silent=True)
    finally:
        np.random.set_state(estado)
    return np.asarray(phi, dtype=np.float64).reshape(-1)[:m]


def _rangos(x: np.ndarray) -> np.ndarray:
    from scipy.stats import rankdata

    return rankdata(x)


def acuerdo(a, b, k: int) -> Dict:
    """Coincidencia de los `k` primeros sensores y correlación de Spearman entre dos conjuntos de aportes."""
    a, b = np.asarray(a, dtype=np.float64), np.asarray(b, dtype=np.float64)
    coincidencia = len(set(ordenar(a)[:k].tolist()) & set(ordenar(b)[:k].tolist()))
    ra, rb = _rangos(a), _rangos(b)
    if ra.std() == 0 or rb.std() == 0:
        correlacion = 0.0
    else:
        correlacion = float(np.corrcoef(ra, rb)[0, 1])
    return {"coincidencia": int(coincidencia), "correlacion": correlacion, "k": int(k)}
