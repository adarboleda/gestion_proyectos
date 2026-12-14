"""Particiones de validación cruzada por grupos de 004 y estratificadas por familia (research.md R4, FR-002)."""
from dataclasses import dataclass, field
from typing import Dict, List

import numpy as np

from preparacion_pwr3l.grupos import ORDEN_FAMILIAS, Grupo
from preparacion_pwr3l.verificacion import ErrorFuga


@dataclass
class Particion:
    indice: int
    entrenamiento: List[str] = field(default_factory=list)
    evaluacion: List[str] = field(default_factory=list)
    grupos_evaluacion: List[str] = field(default_factory=list)


def grupos_sin_prueba(reparto) -> List[Grupo]:
    """Grupos del reparto de 004 asignados a entrenamiento o validación."""
    return [g for g in reparto.grupos if reparto.conjunto_de_grupo[g.clave] != "test"]


def formar_particiones(grupos: List[Grupo], k: int, semilla: int) -> List[Particion]:
    """Reparte los grupos completos en `k` particiones, familia por familia.

    En cada familia, los grupos van de mayor a menor tamaño (empates por sorteo con la semilla) a la
    partición con menos corridas de esa familia; ante empate, la de menos corridas en total y luego la
    de menor índice. Determinista: no depende del orden de `grupos`.
    """
    if k < 2:
        raise ValueError(f"el número de particiones debe ser al menos 2 (se pidió {k})")
    generador = np.random.default_rng(semilla)
    destino: Dict[str, int] = {}
    total = [0] * k
    for familia in ORDEN_FAMILIAS:
        de_familia = sorted((g for g in grupos if g.familia == familia), key=lambda g: g.clave)
        if not de_familia:
            continue
        if len(de_familia) < k:
            raise ValueError(f"la familia {familia} tiene {len(de_familia)} grupos, menos que las {k} particiones")
        sorteo = generador.permutation(len(de_familia))
        orden = sorted(range(len(de_familia)), key=lambda i: (-de_familia[i].tamano, int(sorteo[i])))
        de_esta = [0] * k
        for i in orden:
            grupo = de_familia[i]
            elegida = min(range(k), key=lambda p: (de_esta[p], total[p], p))
            destino[grupo.clave] = elegida
            de_esta[elegida] += grupo.tamano
            total[elegida] += grupo.tamano
    ordenados = sorted(grupos, key=lambda g: g.clave)
    todas = [c.id for g in ordenados for c in g.corridas]
    particiones = []
    for p in range(k):
        propios = [g for g in ordenados if destino[g.clave] == p]
        evaluacion = [c.id for g in propios for c in g.corridas]
        excluidas = set(evaluacion)
        particiones.append(Particion(p, [rid for rid in todas if rid not in excluidas], evaluacion,
                                     [g.clave for g in propios]))
    return particiones


def verificar_particiones(particiones: List[Particion], reparto) -> None:
    """Lanza `ErrorFuga` si alguna partición mezcla entrenamiento y evaluación, parte un grupo, usa
    corridas de prueba o no cubre exactamente las corridas de entrenamiento y validación."""
    violaciones: List[str] = []
    grupo_de = {c.id: g.clave for g in reparto.grupos for c in g.corridas}
    esperadas = {rid for rid, conjunto in reparto.conjunto_de_corrida.items() if conjunto != "test"}
    vistas: Dict[str, int] = {}
    particion_de_grupo: Dict[str, int] = {}
    for p in particiones:
        cruce = set(p.entrenamiento) & set(p.evaluacion)
        if cruce:
            violaciones.append(f"partición {p.indice}: {sorted(cruce)} en entrenamiento y evaluación")
        for rid in list(p.entrenamiento) + list(p.evaluacion):
            if reparto.conjunto_de_corrida.get(rid) == "test":
                violaciones.append(f"partición {p.indice}: la corrida de prueba {rid} no puede usarse")
        for rid in p.evaluacion:
            if rid in vistas:
                violaciones.append(f"la corrida {rid} se evalúa en las particiones {vistas[rid]} y {p.indice}")
            vistas[rid] = p.indice
            clave = grupo_de.get(rid, rid)
            previa = particion_de_grupo.setdefault(clave, p.indice)
            if previa != p.indice:
                violaciones.append(f"el grupo {clave} aparece en las particiones {previa} y {p.indice}")
        grupos_eval = {grupo_de.get(rid, rid) for rid in p.evaluacion}
        for rid in p.entrenamiento:
            if grupo_de.get(rid, rid) in grupos_eval:
                violaciones.append(f"partición {p.indice}: el grupo de {rid} está en entrenamiento y evaluación")
    faltan = esperadas - set(vistas)
    if faltan:
        violaciones.append(f"corridas de entrenamiento o validación sin evaluar: {sorted(faltan)}")
    if violaciones:
        raise ErrorFuga(sorted(set(violaciones)))
