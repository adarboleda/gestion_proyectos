"""Validación cruzada de las configuraciones con las mismas particiones (FR-002, FR-005, FR-007).

PyTorch se importa dentro de las funciones que entrenan, para que `ResultadoParticion` y el resto del
paquete se puedan usar sin él.
"""
import sys
from dataclasses import dataclass
from typing import Dict, List, Optional

import numpy as np

from busqueda_fnn.caracteristicas import apilar
from busqueda_fnn.config import PARTICION_FINAL, REGIONES, Configuracion
from busqueda_fnn.metricas import error_combinado, escalas_region, metricas_region


@dataclass
class ResultadoParticion:
    configuracion: Configuracion
    particion: int
    estado: str  # "completado" o "fallido"
    filas: Dict[str, int]
    metricas: Optional[Dict]  # región -> objetivo -> {mae, rmse, r2}, o None si falló
    escala: Dict[str, Dict[str, float]]
    error_combinado: Dict[str, Optional[float]]
    segundos: float


def semilla_entrenamiento(semilla: int, particion: int, indice_configuracion: int) -> int:
    """Semilla de cada entrenamiento (research.md R7)."""
    return semilla + 1000 * particion + indice_configuracion


def entrenar_y_evaluar(entrenamiento: List, evaluacion: List, configuracion: Configuracion, particion: int,
                       epocas: int, semilla: int, escala: Optional[Dict] = None) -> ResultadoParticion:
    """Entrena con `entrenamiento` y mide el error en `evaluacion`, en plena potencia y en global."""
    from busqueda_fnn.red import entrenar, predecir

    escala = escala if escala is not None else escalas_region(entrenamiento)
    _, y, plena = apilar(evaluacion)
    filas = {"plena": int(plena.sum()), "global": int(len(y))}
    estimador = entrenar(entrenamiento, configuracion, epocas, semilla)
    metricas = None
    if estimador.estado == "completado":
        pred = np.vstack([predecir(estimador, c) for c in evaluacion])
        if np.isfinite(pred).all():
            mascaras = {"plena": plena, "global": np.ones(len(y), dtype=bool)}
            metricas = {region: metricas_region(y, pred, mascaras[region]) for region in REGIONES}
    estado = "completado" if metricas is not None else "fallido"
    combinado = {region: error_combinado(metricas[region], escala[region]) if metricas else None
                 for region in REGIONES}
    return ResultadoParticion(configuracion, particion, estado, filas, metricas, escala, combinado,
                              estimador.segundos)


def validacion_cruzada(corridas_por_id: Dict, particiones: List, configuraciones: List[Configuracion],
                       epocas: int, semilla: int, registro=sys.stderr) -> List[ResultadoParticion]:
    """Un resultado por configuración y partición, en el orden de `configuraciones` y de `particiones`."""
    preparadas = []
    for p in particiones:
        entrenamiento = [corridas_por_id[rid] for rid in p.entrenamiento]
        evaluacion = [corridas_por_id[rid] for rid in p.evaluacion]
        preparadas.append((p, entrenamiento, evaluacion, escalas_region(entrenamiento)))
    resultados = []
    for i, configuracion in enumerate(configuraciones):
        for p, entrenamiento, evaluacion, escala in preparadas:
            resultados.append(entrenar_y_evaluar(entrenamiento, evaluacion, configuracion, p.indice, epocas,
                                                 semilla_entrenamiento(semilla, p.indice, i), escala))
        if registro is not None:
            propios = resultados[-len(preparadas):]
            completadas = sum(r.estado == "completado" for r in propios)
            print(f"[{i + 1}/{len(configuraciones)}] {configuracion.nombre}: {completadas}/{len(propios)} particiones "
                  f"en {sum(r.segundos for r in propios):.1f} s", file=registro)
    return resultados


def evaluar_final(corridas_entrenamiento: List, corridas_prueba: List, configuraciones: List[Configuracion],
                  epocas: int, semilla: int) -> List[ResultadoParticion]:
    """Entrena cada configuración con entrenamiento + validación y la evalúa una sola vez en prueba (FR-010)."""
    escala = escalas_region(corridas_entrenamiento)
    return [entrenar_y_evaluar(corridas_entrenamiento, corridas_prueba, configuracion, PARTICION_FINAL, epocas,
                               semilla_entrenamiento(semilla, PARTICION_FINAL, i), escala)
            for i, configuracion in enumerate(configuraciones)]
