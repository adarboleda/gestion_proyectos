"""Explicación de los diagnósticos de la Etapa 1 y la Etapa 2: sensores, aportes y frases (015).

`explicar_etapa1` y `explicar_etapa2` devuelven un diccionario con el diagnóstico, una explicación por
clase explicada (la recomendada o, si el diagnóstico es incierto, las dos más probables) y los avisos
consultivos. La explicación en el instante `t` usa solo filas hasta `t`.
"""
from typing import Dict, List, Optional

import numpy as np

from clasificador_etapa2.canales import desviacion_pico
from clasificador_etapa2.config import FAMILIA_ACTIVADORA, INCIERTO, NO_APLICA
from explicabilidad import atribucion
from explicabilidad.catalogo import sensor
from explicabilidad.config import (
    APORTE_MIN,
    AVISO,
    AVISO_LIMITE,
    K_LISTA,
    K_SENSORES,
    METODOS,
    MOTIVO_ADITIVIDAD,
    MOTIVO_ERROR_SHAP,
    MOTIVO_SIN_SHAP,
    SEMILLA,
    TOL_ADITIVIDAD,
)
from explicabilidad.frases import frase_sensor, frase_sin_destacado, nota_redundancia
from explicabilidad.juego import Juego, juego_etapa1, juego_etapa2


def _comprobar_metodo(metodo: str) -> None:
    if metodo not in METODOS:
        raise ValueError(f"El método {metodo!r} no existe; use uno de {', '.join(METODOS)}.")


def _numero(valor: float, decimales: int = 2) -> str:
    return f"{valor:.{decimales}f}".replace(".", ",")


def _shap_con_respaldo(juego: Juego, semilla: int):
    """SHAP; si no está instalado, falla o incumple la aditividad, devuelve la oclusión con el motivo."""
    try:
        aportes = atribucion.aportes_shap(juego, semilla=semilla)
    except atribucion.ShapNoDisponible:
        return [(atribucion.aportes_oclusion(juego), "oclusion", MOTIVO_SIN_SHAP)]
    except Exception as error:  # cualquier fallo de SHAP se registra y se usa el respaldo
        return [(atribucion.aportes_oclusion(juego), "oclusion", MOTIVO_ERROR_SHAP.format(error=error))]
    if abs(float(np.sum(aportes)) + juego.valor_base - juego.probabilidad) > TOL_ADITIVIDAD:
        return [(atribucion.aportes_oclusion(juego), "oclusion", MOTIVO_ADITIVIDAD)]
    return [(aportes, "shap", "")]


def _calcular(juego: Juego, metodo: str, semilla: int):
    """Lista de (aportes, método usado, motivo del cambio de método) según el método pedido."""
    if metodo == "shap":
        return [(atribucion.aportes_shap(juego, semilla=semilla), "shap", "")]
    if metodo == "oclusion":
        return [(atribucion.aportes_oclusion(juego), "oclusion", "")]
    resultado = _shap_con_respaldo(juego, semilla)
    if metodo == "ambos" and resultado[0][1] == "shap":
        resultado.append((atribucion.aportes_oclusion(juego), "oclusion", ""))
    return resultado


def _clases_a_explicar(juego_base: Juego, firme: bool) -> List[str]:
    if firme:
        return [juego_base.clase]
    orden = np.argsort(-juego_base.probabilidades, kind="stable")[:2]
    return [juego_base.clases[i] for i in orden]


def _principales(juego: Juego, aportes: np.ndarray, ventana_raw: np.ndarray, referencia, canal: bool,
                 k: int) -> List[Dict]:
    orden = atribucion.ordenar(aportes)
    if canal:
        elegidos = list(orden)
    else:
        elegidos = [j for j in orden[:k] if aportes[j] >= APORTE_MIN]
    resultado = []
    for j in elegidos:
        variable = juego.jugadores[j]
        valores = ventana_raw[:, j]
        valor_normal = None if canal else float(referencia.valores[j])
        frase = frase_sensor(variable, valores, float(aportes[j]), juego.clase, valor_normal, canal=canal)
        resultado.append({
            "sensor": variable, "aporte": float(aportes[j]), "unidad": sensor(variable).unidad,
            "valor_inicial": float(valores[0]), "valor_final": float(valores[-1]), "frase": frase,
        })
    return resultado


def _resumen(diagnostico: str, firme: bool, juego: Juego, principales: List[Dict], sin_destacado: bool,
             umbral: float) -> str:
    probabilidad = _numero(float(juego.probabilidades[juego.indice_clase]))
    if firme:
        partes = [f"Diagnóstico: {diagnostico} (probabilidad {probabilidad})."]
    else:
        partes = [f"No hay diagnóstico firme (ninguna clase alcanza {_numero(umbral)}); "
                  f"se explica la clase {juego.clase} (probabilidad {probabilidad})."]
    if sin_destacado:
        partes.append(frase_sin_destacado(juego.clase))
    else:
        partes.append("Sensores que lo justifican: " + " ".join(p["frase"] for p in principales))
        nota = nota_redundancia([p["sensor"] for p in principales])
        if nota:
            partes.append(nota)
    partes.append(AVISO_LIMITE)
    partes.append(AVISO)
    return " ".join(partes)


def _armar(etapa: str, clasificador, juego_fn, serie, referencia, metodo: str, k: int, semilla: int,
           instante: Optional[int], canal: bool, ventana_raw_fn, incierto: str) -> Dict:
    _comprobar_metodo(metodo)
    juego_base = juego_fn(clasificador, serie, referencia, instante=instante)
    clases = juego_base.clases
    maxima = float(juego_base.probabilidades.max())
    firme = maxima >= clasificador.umbral
    diagnostico = clases[int(np.argmax(juego_base.probabilidades))] if firme else incierto
    ventana_raw = ventana_raw_fn(serie, instante, juego_base.filas_reales)
    explicaciones, acuerdos = [], {}
    for clase in _clases_a_explicar(juego_base, firme):
        juego = juego_base if clase == juego_base.clase else juego_fn(
            clasificador, serie, referencia, instante=instante, clase=clase)
        resultados = _calcular(juego, metodo, semilla)
        for aportes, usado, motivo in resultados:
            principales = _principales(juego, aportes, ventana_raw, referencia, canal, k)
            sin_destacado = not principales
            explicaciones.append({
                "clase_explicada": clase, "metodo": usado, "motivo_metodo": motivo,
                "valor_base": juego.valor_base, "probabilidad": juego.probabilidad,
                "aportes": {v: float(a) for v, a in zip(juego.jugadores, aportes)},
                "principales": principales, "sin_destacado": sin_destacado,
                "frase_resumen": _resumen(diagnostico, firme, juego, principales, sin_destacado,
                                          clasificador.umbral),
            })
        if len(resultados) == 2:
            acuerdos[clase] = atribucion.acuerdo(resultados[0][0], resultados[1][0], K_SENSORES[etapa])
    return {
        "etapa": etapa, "instante_s": juego_base.instante, "ventana_s": juego_base.filas_reales,
        "diagnostico": diagnostico, "firme": firme,
        "probabilidades": {c: float(p) for c, p in zip(clases, juego_base.probabilidades)},
        "explicaciones": explicaciones, "acuerdos": acuerdos, "aviso": AVISO, "aviso_limite": AVISO_LIMITE,
    }


def _ventana_raw_etapa1(serie, instante, filas) -> np.ndarray:
    arr = np.asarray(serie, dtype=np.float64)
    if instante is not None:
        arr = arr[: instante + 1]
    return arr[-filas:]


def explicar_etapa1(clasificador, serie, referencia, *, metodo: str = "auto", k: int = K_LISTA,
                    semilla: int = SEMILLA, instante: Optional[int] = None) -> Dict:
    """Explica el diagnóstico de la Etapa 1 con los sensores que lo justifican.

    `serie`: (T, 26) sin escalar hasta el instante actual (o hasta `instante`). `referencia`: de
    `referencia_etapa1`. Lanza `ValueError` si la serie es inválida o el método es desconocido.
    """
    return _armar("etapa1", clasificador, juego_etapa1, serie, referencia, metodo, k, semilla, instante,
                  False, _ventana_raw_etapa1, "INCIERTO")

def _ventana_raw_etapa2(serie, instante, filas) -> np.ndarray:
    """Canales de desviación pico (los que ve el modelo) de los últimos segundos."""
    arr = np.asarray(serie, dtype=np.float64)
    if instante is not None:
        arr = arr[: instante + 1]
    pico = np.column_stack([desviacion_pico(arr[:, i]) for i in range(arr.shape[1])])
    return pico[-filas:]


def explicar_etapa2(clasificador, serie, familia_etapa1: str, referencia, *, metodo: str = "auto",
                    k: int = K_LISTA, semilla: int = SEMILLA, instante: Optional[int] = None) -> Dict:
    """Explica la rama (caliente o fría) decidida por la Etapa 2 con sus canales PWR y PWNT.

    `serie`: (T, 2) de PWR y PWNT sin escalar desde t = 0. Si `familia_etapa1` no es LOCA responde
    `NO_APLICA` sin calcular nada. Es una explicación consultiva de la decisión del modelo.
    """
    _comprobar_metodo(metodo)
    if familia_etapa1 != FAMILIA_ACTIVADORA:
        return {
            "etapa": "etapa2", "instante_s": None, "ventana_s": None, "diagnostico": NO_APLICA,
            "firme": False, "probabilidades": None, "explicaciones": [], "aviso": AVISO,
            "aviso_limite": AVISO_LIMITE,
        }
    return _armar("etapa2", clasificador, juego_etapa2, serie, referencia, metodo, k, semilla, instante,
                  True, _ventana_raw_etapa2, INCIERTO)