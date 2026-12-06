"""Medición de tiempos por etapa del ciclo completo: diagnóstico, estadísticos y estimación."""

import time
from typing import Dict, Sequence, Tuple

import numpy as np
import torch

from estimador_termico.caracteristicas import (
    aplicar_escalador,
    extraer_caracteristicas_causales,
    invertir_objetivos,
)
from latencia_extremo.config import ETAPA_PEOR_CASO, ETAPAS, ETAPAS_CON_PEOR_CASO, PERCENTILES, TAU_MIN_S


def resumir(tiempos_ms: Sequence[float]) -> Dict[str, float]:
    """Número de muestras, media, percentiles y máximo de una lista de tiempos en milisegundos."""
    t = np.asarray(tiempos_ms, dtype=np.float64)
    if t.size == 0:
        raise ValueError("No hay tiempos que resumir.")
    resumen = {"n": int(t.size), "media_ms": float(t.mean())}
    for p in PERCENTILES:
        resumen[f"p{p}_ms"] = float(np.percentile(t, p))
    resumen["max_ms"] = float(t.max())
    return resumen


def _ms(inicio: float) -> float:
    return (time.perf_counter() - inicio) * 1000.0


def medir_ciclo(clas1, clas2, estimador, serie: np.ndarray, canales: np.ndarray) -> Tuple[Dict[str, float], Dict]:
    """Ejecuta el ciclo completo sobre el prefijo `serie` (t+1, 26) y mide cada etapa.

    `canales` es (t+1, 2) con [PWR, PWNT] sin escalar. Devuelve los tiempos en milisegundos y
    la última estimación (DNBR, PCT) y la recomendación de la Etapa 1, para comprobar que
    la medición ejecuta el mismo camino que el uso real.
    """
    tiempos: Dict[str, float] = {}

    inicio = time.perf_counter()
    r1 = clas1.clasificar(serie)
    tiempos["diagnostico_etapa1"] = _ms(inicio)

    inicio = time.perf_counter()
    clas2.clasificar(canales, familia_etapa1=r1["recomendacion"])
    tiempos["diagnostico_etapa2"] = _ms(inicio)

    inicio = time.perf_counter()
    clas2.clasificar(canales, familia_etapa1="LOCA")
    tiempos[ETAPA_PEOR_CASO] = _ms(inicio)

    inicio = time.perf_counter()
    feat = extraer_caracteristicas_causales(serie)
    tiempos["estadisticos_causales"] = _ms(inicio)

    inicio = time.perf_counter()
    x = aplicar_escalador(estimador.escalador_x, feat, clip=10.0)
    estimador.modelo.eval()
    with torch.no_grad():
        pred_norm = estimador.modelo(torch.from_numpy(x)).numpy()
    pred_trans = pred_norm * estimador.escalador_y.escala + estimador.escalador_y.media
    pred = invertir_objetivos(pred_trans, modo_dnbr=estimador.modo_dnbr)
    tiempos["normalizacion_y_estimacion"] = _ms(inicio)

    salidas = {
        "dnbr": float(pred[-1, 0]),
        "pct": float(pred[-1, 1]),
        "recomendacion_etapa1": r1["recomendacion"],
    }
    return tiempos, salidas


def medir_corridas(clas1, clas2, estimador, series: np.ndarray, canales: np.ndarray) -> Dict:
    """Mide el ciclo en cada instante válido (t ≥ TAU_MIN_S - 1) de cada corrida.

    `series` es (N, T, 26) y `canales` es (N, T, 2). Se descarta una primera ejecución como
    calentamiento para que no sesgue los tiempos.
    """
    if series.ndim != 3 or canales.ndim != 3 or series.shape[:2] != canales.shape[:2]:
        raise ValueError("Se esperaban series (N, T, 26) y canales (N, T, 2) con la misma (N, T).")
    n_corridas, T = series.shape[0], series.shape[1]
    medir_ciclo(clas1, clas2, estimador, series[0, :TAU_MIN_S], canales[0, :TAU_MIN_S])  # calentamiento

    por_etapa: Dict[str, list] = {e: [] for e in ETAPAS_CON_PEOR_CASO}
    total: list = []
    for n in range(n_corridas):
        for t in range(TAU_MIN_S - 1, T):
            tiempos, _ = medir_ciclo(clas1, clas2, estimador, series[n, : t + 1], canales[n, : t + 1])
            for etapa in ETAPAS_CON_PEOR_CASO:
                por_etapa[etapa].append(tiempos[etapa])
            total.append(sum(tiempos[e] for e in ETAPAS))

    return {
        "instantes": len(total),
        "etapas": {etapa: resumir(por_etapa[etapa]) for etapa in ETAPAS_CON_PEOR_CASO},
        "total": resumir(total),
    }
