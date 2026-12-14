"""Explicación del diagnóstico del asistente en los instantes fijos de 015, junto a su recomendación (016).

Se explica el diagnóstico que el asistente da en ese segundo (el de la línea de tiempo) con SHAP y, si no está
disponible o falla en un instante, con el respaldo por oclusión y el motivo. No recalcula el contraste entre
métodos de 015: solo cuenta cuántas explicaciones salieron por cada método.
"""
import time
from typing import Dict, List

import numpy as np

from clasificador_etapa1.config import FAMILIA_DE_CLASE
from evaluacion_fase4.componentes import Componentes
from evaluacion_fase4.config import NO_APLICA
from explicabilidad.config import INSTANTES_S
from explicabilidad.evaluacion import instantes_prueba
from explicabilidad.explicador import explicar_etapa1, explicar_etapa2
from preparacion_pwr3l.config import VARIABLES_ENTRADA


def _registro(etapa: str, corrida, instante: int, resultado: Dict, e: Dict, coincide: bool) -> Dict:
    return {
        "etapa": etapa, "corrida": corrida.id, "clase_real": corrida.clase, "instante_s": instante,
        "diagnostico": resultado["diagnostico"], "firme": resultado["firme"],
        "clase_explicada": e["clase_explicada"], "metodo": e["metodo"], "motivo_metodo": e["motivo_metodo"],
        "valor_base": e["valor_base"], "probabilidad": e["probabilidad"], "aportes": e["aportes"],
        "principales": e["principales"], "sin_destacado": e["sin_destacado"], "frase_resumen": e["frase_resumen"],
        "coincide_con_linea": coincide,
    }


def _sin_aplicar(corrida, instante: int, resultado: Dict, coincide: bool) -> Dict:
    """Registro de la Etapa 2 cuando el diagnóstico no es LOCA: no se calcula nada para ella."""
    return {
        "etapa": "etapa2", "corrida": corrida.id, "clase_real": corrida.clase, "instante_s": instante,
        "diagnostico": NO_APLICA, "firme": False, "clase_explicada": "", "metodo": "", "motivo_metodo": "",
        "valor_base": None, "probabilidad": None, "aportes": {}, "principales": [], "sin_destacado": False,
        "frase_resumen": "La Etapa 2 no se aplica: el diagnóstico de la Etapa 1 no es LOCA.",
        "coincide_con_linea": coincide,
    }


def explicar_instantes(c: Componentes, filas: List[Dict], usar_shap: bool, semilla: int = None) -> Dict:
    """Explica los instantes fijos de cada corrida de prueba y marca `explicado` en esas filas de la línea.

    Devuelve `registros` (uno por instante, etapa y clase explicada), `esperados` y `omitidos` (instantes fuera de
    las filas de la corrida), `por_metodo` (explicaciones por SHAP y por oclusión) y `usar_shap`.
    """
    semilla = c.semilla if semilla is None else semilla
    metodo = "auto" if usar_shap else "oclusion"
    por_instante = {(f["corrida"], f["segundo"]): f for f in filas}
    pares = instantes_prueba(c.pruebas, c.inicios)
    esperados = sum(1 if FAMILIA_DE_CLASE[x.clase] == "NORM" else len(INSTANTES_S) for x in c.pruebas)
    registros = []
    for corrida, t in pares:
        fila = por_instante[(corrida.id, t)]
        serie1 = np.asarray(corrida.serie[:, : len(VARIABLES_ENTRADA)], dtype=np.float64)
        inicio = time.perf_counter()
        resultado1 = explicar_etapa1(c.clasificador1, serie1, c.referencia1, metodo=metodo, semilla=semilla, instante=t)
        c.tiempos.append({"etapa": "explicacion", "componente": "etapa1", "segundos": time.perf_counter() - inicio})
        coincide = resultado1["diagnostico"] == fila["diagnostico"]
        registros += [_registro("etapa1", corrida, t, resultado1, e, coincide) for e in resultado1["explicaciones"]]

        inicio = time.perf_counter()
        resultado2 = explicar_etapa2(c.clasificador2, c.series2[corrida.id], fila["diagnostico"], c.referencia2,
                                     metodo=metodo, semilla=semilla, instante=t)
        if resultado2["diagnostico"] != NO_APLICA:
            c.tiempos.append({"etapa": "explicacion", "componente": "etapa2", "segundos": time.perf_counter() - inicio})
        coincide = (fila["diagnostico"] != "LOCA") if resultado2["diagnostico"] == NO_APLICA \
            else resultado2["diagnostico"] == fila["rama"]
        if resultado2["explicaciones"]:
            registros += [_registro("etapa2", corrida, t, resultado2, e, coincide) for e in resultado2["explicaciones"]]
        else:
            registros.append(_sin_aplicar(corrida, t, resultado2, coincide))
        fila["explicado"] = True
    explicados = [r for r in registros if r["diagnostico"] != NO_APLICA]
    return {
        "registros": registros, "esperados": esperados, "omitidos": esperados - len(pares),
        "por_metodo": {m: sum(1 for r in explicados if r["metodo"] == m) for m in ("shap", "oclusion")},
        "usar_shap": usar_shap,
    }
