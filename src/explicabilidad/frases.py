"""Frases legibles en unidades físicas para cada sensor señalado (015).

La frase describe qué hizo el sensor en la ventana que vio el modelo (valores inicial y final, cambio),
dónde está respecto de lo normal y hacia qué clase empuja. Solo usa valores calculados de los datos y
unidades del catálogo; si una unidad no está documentada, lo dice.
"""
from typing import Optional, Sequence

import numpy as np

from explicabilidad.catalogo import ruido, sensor
from explicabilidad.config import APORTE_MIN, PARES_REDUNDANTES, RUIDO_MULT

# Artículo y nombre de los canales de la Etapa 2 (desviaciones pico)
_DE_CANAL = {"PWR": "de la potencia térmica", "PWNT": "del flujo neutrónico"}


def _num(valor: float, decimales: int) -> str:
    texto = f"{valor:.{decimales}f}"
    if float(texto) == 0.0:  # un valor que redondea a cero no lleva signo menos
        texto = texto.lstrip("-")
    return texto.replace(".", ",")


def _con_unidad(valor: float, decimales: int, unidad: str) -> str:
    return f"{_num(valor, decimales)} {unidad}".rstrip()


def _de_nombre(variable: str) -> str:
    if variable in _DE_CANAL:
        return _DE_CANAL[variable]
    nombre = sensor(variable).nombre
    return "de " + nombre[0].lower() + nombre[1:]


def frase_sensor(
    variable: str,
    valores: Sequence[float],
    aporte: float,
    clase: str,
    referencia: Optional[float] = None,
    canal: bool = False,
) -> str:
    """Frase del sensor `variable` con su ventana real `valores` (los segundos que vio el modelo).

    `canal=True` es para los canales de desviación pico de la Etapa 2: cita el pico y su nivel sin
    distinguir «subió» de «estable». `referencia` es el valor normal en unidades físicas.
    """
    s = sensor(variable)
    serie = np.asarray(valores, dtype=np.float64)
    segundos = len(serie)
    inicial, final = float(serie[0]), float(serie[-1])
    unidad = s.unidad
    empuje = f"empuja hacia {clase} ({f'{aporte:+.3f}'.replace('.', ',')})"
    nota_unidad = "" if unidad else " (unidad no documentada)"
    if canal:
        return (f"La desviación pico {_de_nombre(variable)} ({variable}) pasó de "
                f"{_num(inicial, s.decimales)} a {_con_unidad(final, s.decimales, unidad)} "
                f"en los últimos {segundos} s; {empuje}{nota_unidad}.")
    sigma = ruido(variable, referencia)
    umbral = RUIDO_MULT * sigma if sigma is not None else 0.0
    cambio = final - inicial
    if abs(cambio) >= umbral and cambio != 0.0:
        verbo = "subió" if cambio > 0 else "bajó"
        movimiento = f"{verbo} {_con_unidad(abs(cambio), s.decimales, unidad)} en los últimos {segundos} s"
    else:
        movimiento = f"se mantuvo estable en los últimos {segundos} s"
    tramo = f"(de {_num(inicial, s.decimales)} a {_con_unidad(final, s.decimales, unidad)})"
    if referencia is None:
        nivel = ""
    else:
        normal = f"({_con_unidad(float(referencia), s.decimales, unidad)})"
        if sigma is not None and final - referencia <= -umbral:
            nivel = f"; por debajo de lo normal {normal}"
        elif sigma is not None and final - referencia >= umbral:
            nivel = f"; por encima de lo normal {normal}"
        else:
            nivel = f"; dentro de lo normal {normal}"
    return f"{s.nombre} ({variable}) {movimiento} {tramo}{nivel}; {empuje}{nota_unidad}."


def nota_redundancia(variables: Sequence[str]) -> Optional[str]:
    """Nota si ambos sensores de un par redundante (lazos A y B) están entre los señalados."""
    presentes = set(variables)
    pares = [f"{a} y {b}" for a, b in PARES_REDUNDANTES if a in presentes and b in presentes]
    if not pares:
        return None
    return (f"Nota: {', '.join(pares)} son sensores redundantes de los lazos A y B; "
            "su aporte puede repartirse entre ambos.")


def frase_sin_destacado(clase: str) -> str:
    """Frase cuando ningún sensor alcanza el aporte mínimo a favor de la clase."""
    minimo = f"{APORTE_MIN:.2f}".replace(".", ",")
    return (f"Ningún sensor se destaca: ninguno aporta más de {minimo} en probabilidad a favor de {clase}.")
