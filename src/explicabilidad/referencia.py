"""Referencia de operación normal: mediana por sensor de las corridas NORM de entrenamiento (015).

Es el valor al que se «neutraliza» un sensor (oclusión) y el fondo de SHAP. Solo se usan las corridas
NORM listadas como entrenamiento en el `modelo.json` guardado; nunca las de validación, prueba ni las
de evento.
"""
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Sequence, Tuple

import numpy as np

from clasificador_etapa1.config import FAMILIA_DE_CLASE
from preparacion_pwr3l.config import VARIABLES_ENTRADA
from preparacion_pwr3l.descubrimiento import Corrida
from preparacion_pwr3l.verificacion import ErrorFuga


@dataclass(eq=False)
class Referencia:
    etapa: str  # "etapa1" o "etapa2"
    variables: Tuple[str, ...]
    valores: np.ndarray  # mediana en unidades físicas, (26,) o (2,)
    escalada: np.ndarray  # (valores − media) / escala con el escalador guardado
    corridas: List[str] = field(default_factory=list)  # ids de las corridas NORM usadas


def verificar_modelo(corridas: Sequence[Corrida], configuracion: Dict) -> None:
    """Comprueba que los ids del `modelo.json` existen y que prueba no se cruza con entrenamiento."""
    listas = configuracion["corridas"]
    existentes = {c.id for c in corridas}
    faltan = sorted({i for conjunto in listas.values() for i in conjunto} - existentes)
    if faltan:
        raise ValueError(
            "El modelo guardado menciona corridas que no están en los datos actuales "
            f"({', '.join(faltan[:5])}{'…' if len(faltan) > 5 else ''}): el reparto cambió; "
            "regenere el modelo con su comando de entrenamiento."
        )
    violaciones = []
    prueba = set(listas["test"])
    for conjunto in ("train", "val"):
        for rid in sorted(prueba & set(listas[conjunto])):
            violaciones.append(f"la corrida {rid} está en prueba y también en {conjunto}")
    if violaciones:
        raise ErrorFuga(violaciones)


def _normales_de_entrenamiento(corridas: Sequence[Corrida], configuracion: Dict) -> List[Corrida]:
    entrenamiento = set(configuracion["corridas"]["train"])
    normales = [
        c for c in corridas
        if c.id in entrenamiento and FAMILIA_DE_CLASE.get(c.clase) == "NORM" and c.serie is not None
    ]
    if not normales:
        raise ValueError("No hay corridas NORM de entrenamiento para calcular la referencia de operación normal.")
    return sorted(normales, key=lambda c: c.id)


def _escalar(valores: np.ndarray, configuracion: Dict) -> np.ndarray:
    media = np.asarray(configuracion["escalador"]["media"], dtype=np.float64)
    escala = np.asarray(configuracion["escalador"]["escala"], dtype=np.float64)
    return (valores - media) / escala


def referencia_etapa1(corridas: Sequence[Corrida], configuracion: Dict) -> Referencia:
    """Mediana de las 26 entradas en todas las filas de las corridas NORM de entrenamiento."""
    verificar_modelo(corridas, configuracion)
    normales = _normales_de_entrenamiento(corridas, configuracion)
    filas = np.concatenate([np.asarray(c.serie[:, : len(VARIABLES_ENTRADA)], dtype=np.float64) for c in normales])
    valores = np.median(filas, axis=0)
    return Referencia("etapa1", tuple(configuracion.get("variables", VARIABLES_ENTRADA)), valores,
                      _escalar(valores, configuracion), [c.id for c in normales])


def referencia_etapa2(
    corridas: Sequence[Corrida], configuracion: Dict, canales_de: Callable[[Corrida], np.ndarray]
) -> Referencia:
    """Mediana de los canales de desviación pico (PWR, PWNT) en las corridas NORM de entrenamiento.

    `canales_de(corrida)` devuelve la matriz (300, 2) de esos canales (en producción,
    `clasificador_etapa2.canales.canales_corrida` con el origen de los datos).
    """
    verificar_modelo(corridas, configuracion)
    normales = _normales_de_entrenamiento(corridas, configuracion)
    filas = np.concatenate([np.asarray(canales_de(c), dtype=np.float64) for c in normales])
    valores = np.median(filas, axis=0)
    return Referencia("etapa2", tuple(configuracion["canales"]), valores,
                      _escalar(valores, configuracion), [c.id for c in normales])
