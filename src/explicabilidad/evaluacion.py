"""Evaluación de las explicaciones sobre las corridas de prueba (015).

Para cada corrida de prueba se explica el diagnóstico en instantes fijos (+10 s y +30 s del inicio del
evento; t = 60 s en NORM) con SHAP y con oclusión, y se mide: qué sensores quedan entre los primeros,
la fidelidad frente al azar (caída de la probabilidad al ocluir los k sensores señalados frente a k
sorteados), el acuerdo entre métodos y el tiempo por explicación. Se publica lo que salga, sea o no
favorable.
"""
import time
from collections import defaultdict
from typing import Callable, Dict, List, Sequence, Tuple

import numpy as np

from clasificador_etapa1.config import FAMILIA_DE_CLASE
from clasificador_etapa1.muestras import inicio_entero
from explicabilidad import atribucion
from explicabilidad.config import (
    INSTANTE_NORM_S,
    INSTANTES_S,
    K_SENSORES,
    SORTEOS_AZAR,
)
from explicabilidad.explicador import explicar_etapa1, explicar_etapa2
from explicabilidad.juego import juego_etapa1, juego_etapa2
from preparacion_pwr3l.config import PASOS, VARIABLES_ENTRADA
from preparacion_pwr3l.descubrimiento import Corrida


def instantes_prueba(corridas: Sequence[Corrida], inicios: Dict, instantes: Sequence[int] = INSTANTES_S,
                     instante_norm: int = INSTANTE_NORM_S, filas: int = PASOS) -> List[Tuple[Corrida, int]]:
    """Pares (corrida, instante): +10 s y +30 s del inicio en eventos, t = 60 s en NORM, dentro de la serie."""
    pares = []
    for corrida in corridas:
        if FAMILIA_DE_CLASE.get(corrida.clase) == "NORM":
            candidatos = [instante_norm]
        else:
            inicio = inicio_entero(inicios[corrida.id])
            candidatos = [inicio + s for s in instantes]
        pares.extend((corrida, t) for t in candidatos if 0 <= t < filas)
    return pares


def fidelidad(juego, aportes, k: int, semilla: int, sorteos: int = SORTEOS_AZAR) -> Dict:
    """Caída de la probabilidad al ocluir los k sensores señalados frente a k sensores sorteados.

    Los sorteos usan un generador propio (`default_rng(semilla)`), independiente del global.
    """
    m = juego.jugadores_n
    k = min(k, m)
    top = atribucion.ordenar(aportes)[:k]
    z = np.ones((1, m))
    z[0, top] = 0.0
    caida_top = juego.probabilidad - float(juego.valor(z)[0])
    generador = np.random.default_rng(semilla)
    sorteados = np.ones((sorteos, m))
    for i in range(sorteos):
        sorteados[i, generador.choice(m, size=k, replace=False)] = 0.0
    caida_azar = float(np.mean(juego.probabilidad - juego.valor(sorteados)))
    return {"caida_top": float(caida_top), "caida_azar": caida_azar, "supera_azar": bool(caida_top > caida_azar)}


def _registros(etapa, corrida, familia_real, instante, resultado, juego_fn, clasificador, serie, referencia,
               semilla_azar, metodo_pedido):
    """Un registro por clase explicada y método; solo el primero (principal) lleva fidelidad."""
    k = K_SENSORES[etapa]
    registros = []
    for indice, e in enumerate(resultado["explicaciones"]):
        registro = {
            "etapa": etapa, "corrida": corrida.id, "clase_real": corrida.clase, "familia_real": familia_real,
            "instante_s": instante, "diagnostico": resultado["diagnostico"], "firme": resultado["firme"],
            "clase_explicada": e["clase_explicada"], "metodo": e["metodo"], "motivo_metodo": e["motivo_metodo"],
            "principal": indice == 0, "k": k, "valor_base": e["valor_base"], "probabilidad": e["probabilidad"],
            "aportes": e["aportes"], "principales": e["principales"], "sin_destacado": e["sin_destacado"],
            "frase_resumen": e["frase_resumen"],
        }
        if indice == 0:
            juego = juego_fn(clasificador, serie, referencia, instante=instante, clase=e["clase_explicada"])
            aportes = np.array([e["aportes"][v] for v in juego.jugadores])
            registro.update(fidelidad(juego, aportes, k, semilla_azar))
            registro["_aportes"] = aportes
        registros.append(registro)
    return registros


def _evaluar(etapa, pares, clasificador, referencia, semilla, usar_shap, explicar_fn, juego_fn, serie_de,
             familia_de) -> Dict:
    registros, acuerdos, tiempos, errores = [], [], [], []
    for indice, (corrida, instante) in enumerate(pares):
        serie = serie_de(corrida)
        semilla_azar = semilla + indice
        por_metodo = {}
        inicio = time.perf_counter()
        resultado_oc = explicar_fn(clasificador, serie, referencia, metodo="oclusion", instante=instante)
        tiempos.append({"etapa": etapa, "metodo": "oclusion", "segundos": time.perf_counter() - inicio})
        por_metodo["oclusion"] = resultado_oc
        if usar_shap:
            inicio = time.perf_counter()
            resultado_sh = explicar_fn(clasificador, serie, referencia, metodo="auto", semilla=semilla,
                                       instante=instante)
            duracion = time.perf_counter() - inicio
            primero = resultado_sh["explicaciones"][0]
            if primero["metodo"] == "shap":
                por_metodo["shap"] = resultado_sh
                tiempos.append({"etapa": etapa, "metodo": "shap", "segundos": duracion})
            else:
                errores.append({"etapa": etapa, "corrida": corrida.id, "instante_s": instante,
                                "motivo": primero["motivo_metodo"]})
        filas = {}
        for metodo in ("shap", "oclusion"):
            if metodo in por_metodo:
                nuevos = _registros(etapa, corrida, familia_de(corrida), instante, por_metodo[metodo], juego_fn,
                                    clasificador, serie, referencia, semilla_azar, metodo)
                registros.extend(nuevos)
                filas[metodo] = nuevos[0]
        if len(filas) == 2:
            ac = atribucion.acuerdo(filas["shap"]["_aportes"], filas["oclusion"]["_aportes"], K_SENSORES[etapa])
            acuerdos.append({"etapa": etapa, "corrida": corrida.id, "familia_real": familia_de(corrida),
                             "instante_s": instante, **ac})
    for registro in registros:
        registro.pop("_aportes", None)
    return {"registros": registros, "acuerdos": acuerdos, "tiempos": tiempos, "errores": errores}


def evaluar_etapa1(clasificador, corridas: Sequence[Corrida], inicios: Dict, referencia, *, semilla: int,
                   usar_shap: bool) -> Dict:
    """Explica la Etapa 1 en los instantes de prueba de cada corrida (serie de 26 entradas)."""
    return _evaluar(
        "etapa1", instantes_prueba(corridas, inicios), clasificador, referencia, semilla, usar_shap,
        explicar_etapa1, juego_etapa1, lambda c: np.asarray(c.serie[:, : len(VARIABLES_ENTRADA)]),
        lambda c: FAMILIA_DE_CLASE[c.clase])


def evaluar_etapa2(clasificador, series: Dict[str, np.ndarray], corridas: Sequence[Corrida], inicios: Dict,
                   referencia, *, semilla: int, usar_shap: bool) -> Dict:
    """Explica la Etapa 2 sobre las corridas LOCA y LOCAC de prueba, como si la Etapa 1 fuera ideal."""
    ramas = [c for c in corridas if c.clase in ("LOCA", "LOCAC")]

    def explicar(clf, serie, ref, **kwargs):
        return explicar_etapa2(clf, serie, "LOCA", ref, **kwargs)

    return _evaluar("etapa2", instantes_prueba(ramas, inicios), clasificador, referencia, semilla, usar_shap,
                    explicar, juego_etapa2, lambda c: series[c.id], lambda c: c.clase)


def _principales(registros):
    return [r for r in registros if r.get("principal")]


def resumen_sensores(registros: Sequence[Dict]) -> List[Dict]:
    """Por etapa, familia real y método: cuántos diagnósticos tienen cada sensor entre los primeros."""
    grupos = defaultdict(list)
    for r in _principales(registros):
        grupos[(r["etapa"], r["familia_real"], r["metodo"])].append(r)
    filas = []
    for (etapa, familia, metodo), rs in grupos.items():
        n = len(rs)
        veces = defaultdict(int)
        for r in rs:
            for sensor in {p["sensor"] for p in r["principales"][: r["k"]]}:
                veces[sensor] += 1
        for sensor, cuenta in veces.items():
            filas.append({
                "etapa": etapa, "familia_real": familia, "metodo": metodo, "sensor": sensor,
                "veces_entre_primeros": cuenta, "diagnosticos": n, "frecuencia": cuenta / n,
                "aporte_medio": float(np.mean([r["aportes"][sensor] for r in rs])),
            })
    return sorted(filas, key=lambda f: (f["etapa"], f["familia_real"], f["metodo"],
                                        -f["veces_entre_primeros"], f["sensor"]))


def tabla_fidelidad(registros: Sequence[Dict]) -> List[Dict]:
    """Por etapa, método y familia real: caída media al ocluir los señalados frente al azar."""
    grupos = defaultdict(list)
    for r in _principales(registros):
        grupos[(r["etapa"], r["metodo"], r["familia_real"])].append(r)
    return [{
        "etapa": etapa, "metodo": metodo, "familia_real": familia, "diagnosticos": len(rs),
        "caida_media_top": float(np.mean([r["caida_top"] for r in rs])),
        "caida_media_azar": float(np.mean([r["caida_azar"] for r in rs])),
        "fraccion_supera_azar": float(np.mean([1.0 if r["supera_azar"] else 0.0 for r in rs])),
    } for (etapa, metodo, familia), rs in sorted(grupos.items())]


def tabla_acuerdo(acuerdos: Sequence[Dict]) -> List[Dict]:
    """Por etapa y familia real: coincidencia media de los primeros sensores y correlación media."""
    grupos = defaultdict(list)
    for a in acuerdos:
        grupos[(a["etapa"], a["familia_real"])].append(a)
    return [{
        "etapa": etapa, "familia_real": familia, "diagnosticos": len(rs),
        "coincidencia_media": float(np.mean([a["coincidencia"] for a in rs])),
        "correlacion_media": float(np.mean([a["correlacion"] for a in rs])),
    } for (etapa, familia), rs in sorted(grupos.items())]


def tabla_tiempos(tiempos: Sequence[Dict]) -> List[Dict]:
    """Por etapa y método: número de explicaciones, tiempo mediano y percentil 95 (segundos)."""
    grupos = defaultdict(list)
    for t in tiempos:
        grupos[(t["etapa"], t["metodo"])].append(t["segundos"])
    return [{
        "etapa": etapa, "metodo": metodo, "n": len(valores),
        "mediana_s": float(np.median(valores)), "p95_s": float(np.percentile(valores, 95)),
    } for (etapa, metodo), valores in sorted(grupos.items())]
