"""Construcción de perfiles medios (30, 26) por familia exclusivamente desde entrenamiento (016)."""
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

from clasificador_etapa1.config import FAMILIA_DE_CLASE, FAMILIAS, VENTANA_S
from clasificador_etapa1.muestras import inicio_entero, ventanas
from explicabilidad.referencia import verificar_modelo
from preparacion_pwr3l.config import VARIABLES_ENTRADA
from preparacion_pwr3l.descubrimiento import Corrida


@dataclass(eq=False)
class PerfilesClase:
    """Perfiles representativos de cada familia calculados exclusivamente sobre entrenamiento."""

    familias: Tuple[str, ...]
    por_familia_escalado: Dict[str, np.ndarray]
    por_familia_fisico: Dict[str, np.ndarray]
    conteo_corridas: Dict[str, int]
    corridas_train: List[str] = field(default_factory=list)


def _indices_representativos(corrida: Corrida, familia: str, n_filas: int, inicios: Optional[Dict]) -> np.ndarray:
    """Selecciona instantes dentro de la fase desarrollada de la simulación (sin salir de la serie)."""
    min_tau = min(n_filas - 1, VENTANA_S - 1)
    if familia == "NORM":
        return np.arange(min_tau, n_filas, 5, dtype=np.int64)
    if inicios is not None and inicios.get(corrida.id) is not None:
        t0 = inicio_entero(inicios[corrida.id])
        desde = min(n_filas - 1, max(0, t0 + 10))
        hasta = min(n_filas, max(desde + 1, t0 + 61))
        return np.arange(desde, hasta, 5, dtype=np.int64)
    desde = min(n_filas - 1, max(min_tau, n_filas // 4))
    return np.arange(desde, n_filas, 10, dtype=np.int64)


def construir_perfiles(
    corridas: Sequence[Corrida],
    configuracion: Dict,
    inicios: Optional[Dict[str, Optional[float]]] = None,
) -> PerfilesClase:
    """Construye perfiles medios (VENTANA_S, 26) escalados y físicos usando solo corridas `train`.

    Valida ausencia de fuga mediante `explicabilidad.referencia.verificar_modelo`.
    """
    verificar_modelo(corridas, configuracion)
    ids_train = set(configuracion["corridas"]["train"])
    variables = configuracion.get("variables", VARIABLES_ENTRADA)
    n_var = len(variables)
    media = np.asarray(configuracion["escalador"]["media"], dtype=np.float64)
    escala = np.asarray(configuracion["escalador"]["escala"], dtype=np.float64)

    por_fam_corridas: Dict[str, List[Corrida]] = {}
    for c in corridas:
        if c.id not in ids_train or c.serie is None:
            continue
        fam = FAMILIA_DE_CLASE.get(c.clase)
        if fam in configuracion.get("familias", FAMILIAS):
            por_fam_corridas.setdefault(fam, []).append(c)

    if not por_fam_corridas:
        raise ValueError("No hay corridas de entrenamiento utilizables para construir perfiles por familia.")

    por_familia_fisico: Dict[str, np.ndarray] = {}
    por_familia_escalado: Dict[str, np.ndarray] = {}
    conteo_corridas: Dict[str, int] = {}

    for fam in configuracion.get("familias", FAMILIAS):
        lista = por_fam_corridas.get(fam, [])
        if not lista:
            continue
        bloques_fisicos = []
        for c in sorted(lista, key=lambda x: x.id):
            bruta = np.asarray(c.serie[:, :n_var], dtype=np.float64)
            taus = _indices_representativos(c, fam, len(bruta), inicios)
            bloques_fisicos.append(ventanas(bruta.astype(np.float32), taus))
        apilado = np.concatenate(bloques_fisicos, axis=0).astype(np.float64)
        perfil_fis = apilado.mean(axis=0)  # (VENTANA_S, n_var)
        perfil_esc = ((perfil_fis - media) / escala).astype(np.float32)

        por_familia_fisico[fam] = perfil_fis.astype(np.float32)
        por_familia_escalado[fam] = perfil_esc
        conteo_corridas[fam] = len(lista)

    return PerfilesClase(
        familias=tuple(f for f in configuracion.get("familias", FAMILIAS) if f in por_familia_escalado),
        por_familia_escalado=por_familia_escalado,
        por_familia_fisico=por_familia_fisico,
        conteo_corridas=conteo_corridas,
        corridas_train=sorted(ids_train),
    )
