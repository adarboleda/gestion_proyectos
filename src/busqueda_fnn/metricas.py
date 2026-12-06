"""Métricas por región, error combinado normalizado y resumen entre particiones (research.md R5; FR-007).

No depende de PyTorch: opera sobre arreglos y sobre los `ResultadoParticion` de `busqueda.py`.
"""
import math
from typing import Dict, List, Optional

import numpy as np

from busqueda_fnn.caracteristicas import apilar
from busqueda_fnn.config import OBJETIVOS, REGIONES

METRICAS = ("mae", "rmse", "r2")


def _r2(real: np.ndarray, pred: np.ndarray) -> Optional[float]:
    total = float(((real - real.mean()) ** 2).sum())
    if total <= 0.0:
        return None
    return 1.0 - float(((real - pred) ** 2).sum()) / total


def metricas_region(y: np.ndarray, pred: np.ndarray, mascara: np.ndarray) -> Optional[Dict[str, Dict[str, Optional[float]]]]:
    """MAE, RMSE y R² de cada objetivo en las filas de `mascara`; `None` si no hay filas."""
    if not mascara.any():
        return None
    resultado = {}
    for j, objetivo in enumerate(OBJETIVOS):
        real, estimado = y[mascara, j], pred[mascara, j]
        error = estimado - real
        resultado[objetivo] = {
            "mae": float(np.abs(error).mean()),
            "rmse": float(math.sqrt((error ** 2).mean())),
            "r2": _r2(real, estimado),
        }
    return resultado


def escalas_region(corridas: List) -> Dict[str, Dict[str, float]]:
    """Desviación de cada objetivo en plena potencia y en global, con las corridas dadas (entrenamiento)."""
    _, y, m = apilar(corridas)
    filas = {"plena": m, "global": np.ones(len(y), dtype=bool)}
    return {region: {objetivo: float(y[mascara, j].std()) if mascara.any() else float("nan")
                     for j, objetivo in enumerate(OBJETIVOS)}
            for region, mascara in filas.items()}


def error_combinado(metricas: Optional[Dict], escala: Dict[str, float]) -> Optional[float]:
    """(MAE_dnbr/σ_dnbr + MAE_pct/σ_pct)/2; `None` sin métricas o con una σ nula o no finita."""
    if metricas is None:
        return None
    partes = []
    for objetivo in OBJETIVOS:
        sigma = escala.get(objetivo)
        if sigma is None or not math.isfinite(sigma) or sigma <= 0.0:
            return None
        partes.append(metricas[objetivo]["mae"] / sigma)
    return sum(partes) / len(partes)


def _estadistica(valores: List[float]) -> Dict[str, Optional[float]]:
    if not valores:
        return {"media": None, "desv": None, "error_estandar": None, "n": 0}
    arreglo = np.asarray(valores, dtype=float)
    desv = float(arreglo.std(ddof=1)) if len(arreglo) > 1 else 0.0
    return {"media": float(arreglo.mean()), "desv": desv, "error_estandar": desv / math.sqrt(len(arreglo)),
            "n": len(arreglo)}


def resumir(resultados: List) -> List[Dict]:
    """Un resumen por configuración (en orden de aparición): media, desviación y error estándar entre
    particiones completadas, sin contar las fallidas ni las regiones sin datos."""
    por_configuracion: Dict[str, List] = {}
    for r in resultados:
        por_configuracion.setdefault(r.configuracion.nombre, []).append(r)
    resumenes = []
    for nombre, lista in por_configuracion.items():
        configuracion = lista[0].configuracion
        completadas = [r for r in lista if r.estado == "completado"]
        metricas = {}
        for region in REGIONES:
            metricas[region] = {}
            for objetivo in OBJETIVOS:
                metricas[region][objetivo] = {}
                for metrica in METRICAS:
                    valores = [r.metricas[region][objetivo][metrica] for r in completadas
                               if r.metricas and r.metricas.get(region)
                               and r.metricas[region][objetivo][metrica] is not None]
                    estadistica = _estadistica(valores)
                    metricas[region][objetivo][metrica] = {"media": estadistica["media"], "desv": estadistica["desv"]}
        por_particion = {region: {r.particion: r.error_combinado[region] for r in completadas
                                  if r.error_combinado.get(region) is not None}
                         for region in REGIONES}
        resumenes.append({
            "configuracion": nombre,
            "ancho": configuracion.ancho,
            "profundidad": configuracion.profundidad,
            "referencia": configuracion.referencia,
            "parametros": configuracion.parametros,
            "particiones_completadas": len(completadas),
            "particiones_totales": len(lista),
            "metricas": metricas,
            "error_combinado": {region: _estadistica(list(por_particion[region].values())) for region in REGIONES},
            "por_particion": por_particion,
            "segundos": float(sum(r.segundos for r in lista)),
        })
    return resumenes


def _valida(resumen: Dict) -> bool:
    combinado = resumen["error_combinado"]
    return (not resumen["referencia"] and resumen["particiones_completadas"] == resumen["particiones_totales"]
            and combinado["plena"]["media"] is not None and combinado["global"]["media"] is not None)


def elegir(resumenes: List[Dict]) -> Dict:
    """Regla de un error estándar en plena potencia (FR-008, research.md R6).

    Entre las configuraciones de la cuadrícula que completaron todas las particiones: la mejor es la de
    menor error combinado medio en plena potencia; son candidatas las que no superan esa media más su
    error estándar; se elige la candidata de menor error combinado global y, ante empate, la de menos
    parámetros. La referencia no se elige.
    """
    validas = [r for r in resumenes if _valida(r)]
    if not validas:
        raise ValueError("ninguna configuración de la cuadrícula completó todas las particiones; no se puede elegir")

    def plena(r):
        return r["error_combinado"]["plena"]["media"]

    def global_(r):
        return r["error_combinado"]["global"]["media"]

    mejor = min(validas, key=lambda r: (plena(r), r["parametros"]))
    umbral = plena(mejor) + mejor["error_combinado"]["plena"]["error_estandar"]
    candidatas = [r for r in validas if plena(r) <= umbral + 1e-12]
    elegida = min(candidatas, key=lambda r: (global_(r), r["parametros"], r["configuracion"]))
    por_global = min(validas, key=lambda r: (global_(r), r["parametros"], r["configuracion"]))
    referencia = next((r for r in resumenes if r["referencia"]), None)
    ref_plena = referencia["error_combinado"]["plena"]["media"] if referencia else None
    return {
        "regla": "un error estándar en plena potencia; desempate por error combinado global y luego menos parámetros",
        "elegida": elegida["configuracion"],
        "mejor_plena": mejor["configuracion"],
        "umbral": umbral,
        "candidatas": [r["configuracion"] for r in candidatas],
        "por_error_global": por_global["configuracion"],
        "coincide_con_global": elegida["configuracion"] == por_global["configuracion"],
        "referencia": referencia["configuracion"] if referencia else None,
        "referencia_igual_o_mejor": ref_plena is not None and ref_plena <= plena(elegida),
    }


def comparar_con_referencia(resumenes: List[Dict]) -> Dict[str, Dict]:
    """Diferencia pareada por partición (referencia − configuración) de cada configuración frente a la
    referencia, en plena potencia y en global; la mejora es significativa si su media supera su error
    estándar (FR-009)."""
    referencia = next((r for r in resumenes if r["referencia"]), None)
    if referencia is None:
        return {}
    comparacion = {}
    for r in resumenes:
        if r["referencia"]:
            continue
        comparacion[r["configuracion"]] = {}
        for region in REGIONES:
            propias, de_ref = r["por_particion"][region], referencia["por_particion"][region]
            comunes = sorted(set(propias) & set(de_ref))
            estadistica = _estadistica([de_ref[p] - propias[p] for p in comunes])
            media, ee = estadistica["media"], estadistica["error_estandar"]
            comparacion[r["configuracion"]][region] = {
                "diferencia_media": media,
                "error_estandar": ee,
                "mejora_significativa": media is not None and media > 0 and media > ee,
                "n": estadistica["n"],
            }
    return comparacion
