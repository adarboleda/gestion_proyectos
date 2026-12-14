"""Catálogo de sensores de PWR 3L: nombre, unidad y ruido documentados (015).

Fuente de las 26 variables medibles: tabla de variables de la documentación experta del dataset
(`docs/respuesta_experta_fase5/Phase5_feedback_answers.md`): descripción, unidad y ruido σ. La
descripción está traducida al español. `RM1` tiene ruido relativo (5 % del valor).
`PWR` (potencia térmica) no figura en esa tabla: su unidad (%) viene de la funcionalidad 009
(`specs/009-clasificador-etapa2/research.md`) y no tiene ruido documentado.
"""
from dataclasses import dataclass
from typing import Dict, Optional


@dataclass(frozen=True)
class Sensor:
    variable: str
    nombre: str  # descripción en español, con mayúscula inicial
    unidad: str  # vacía si no está documentada
    ruido: Optional[float]  # σ absoluto documentado; None si no hay o si es relativo
    ruido_relativo: Optional[float] = None  # fracción del valor (RM1)
    decimales: int = 1


def _s(variable, nombre, unidad, ruido, decimales=1, relativo=None) -> Sensor:
    return Sensor(variable, nombre, unidad, ruido, relativo, decimales)


SENSORES: Dict[str, Sensor] = {s.variable: s for s in (
    _s("P", "Presión del primario", "bar", 0.4),
    _s("TAVG", "Temperatura media del primario", "°C", 0.5),
    _s("THA", "Temperatura de rama caliente, lazo A", "°C", 0.5),
    _s("THB", "Temperatura de rama caliente, lazo B", "°C", 0.5),
    _s("TCA", "Temperatura de rama fría, lazo A", "°C", 0.5),
    _s("TCB", "Temperatura de rama fría, lazo B", "°C", 0.5),
    _s("WRCA", "Caudal del refrigerante del reactor, lazo A", "t/h", 311.5, 0),
    _s("WRCB", "Caudal del refrigerante del reactor, lazo B", "t/h", 629.0, 0),
    _s("LVPZ", "Nivel del presurizador", "%", 1.0),
    _s("LVCR", "Nivel de agua de la vasija del reactor", "m", 0.08, 2),
    _s("PWNT", "Flujo neutrónico (potencia nuclear)", "%", 0.5),
    _s("PSGA", "Presión del generador de vapor A", "bar", 0.25),
    _s("PSGB", "Presión del generador de vapor B", "bar", 0.25),
    _s("NSGA", "Nivel de rango estrecho del generador de vapor A", "%", 1.0),
    _s("NSGB", "Nivel de rango estrecho del generador de vapor B", "%", 1.0),
    _s("WFWA", "Caudal de agua de alimentación A", "t/h", 27.0, 0),
    _s("WFWB", "Caudal de agua de alimentación B", "t/h", 79.4, 0),
    _s("WSTA", "Caudal de vapor A", "t/h", 27.1, 0),
    _s("WSTB", "Caudal de vapor B", "t/h", 79.8, 0),
    _s("TBLD", "Carga de la turbina", "%", 0.5),
    _s("WHPI", "Caudal de inyección de alta presión", "t/h", 2.1),
    _s("WCHG", "Caudal de carga", "t/h", 1.03, 2),
    _s("WECS", "Caudal total de refrigeración de emergencia (ECCS)", "t/h", 43.2),
    _s("PRB", "Presión de la contención", "bar", 0.015, 3),
    _s("TRB", "Temperatura de la contención", "°C", 0.5),
    _s("RM1", "Monitor de radiación del aire de la contención", "PCTRAN", None, 4, relativo=0.05),
    _s("PWR", "Potencia térmica", "%", None, 2),
)}


def sensor(variable: str) -> Sensor:
    """Devuelve el sensor del catálogo; `KeyError` si la variable no existe."""
    return SENSORES[variable]


def ruido(variable: str, referencia: Optional[float] = None) -> Optional[float]:
    """σ documentado del sensor; para ruido relativo se calcula sobre el valor de `referencia`."""
    s = sensor(variable)
    if s.ruido is not None:
        return s.ruido
    if s.ruido_relativo is not None and referencia is not None:
        return s.ruido_relativo * abs(float(referencia))
    return None
