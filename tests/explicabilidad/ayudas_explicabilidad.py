"""Modelos, series y corridas sintéticos pequeños para las pruebas de explicabilidad (015).

El escalador de los clasificadores sintéticos es la identidad (media 0, escala 1) para que los valores
crudos y los escalados coincidan. En la Etapa 1 solo `P` distingue LOCA de NORM y solo `WFWA`
distingue TRANS; en la Etapa 2 solo el canal `PWR` distingue LOCA de LOCAC. Así hay un sensor
decisivo conocido.
"""
import itertools
from functools import lru_cache

import numpy as np

from preparacion_pwr3l.config import PASOS, VARIABLES, VARIABLES_ENTRADA
from preparacion_pwr3l.descubrimiento import Corrida

IDX = {v: i for i, v in enumerate(VARIABLES_ENTRADA)}
VENTANA = 30
FAMILIAS = ["NORM", "LOCA", "TRANS"]
RAMAS = ["LOCA", "LOCAC"]
CANALES = ["PWR", "PWNT"]


def configuracion_etapa1(corridas=None):
    return {
        "familias": FAMILIAS,
        "variables": list(VARIABLES_ENTRADA),
        "umbral": 0.8,
        "hiperparametros": {"unidades": 8, "capas": 1, "dropout": 0.0},
        "escalador": {"media": [0.0] * 26, "escala": [1.0] * 26, "filas_ajuste": 1},
        "corridas": corridas or {"train": [], "val": [], "test": []},
    }


def configuracion_etapa2(corridas=None):
    return {
        "clases": RAMAS,
        "canales": CANALES,
        "umbral": 0.8,
        "hiperparametros": {"unidades": 8, "capas": 1, "dropout": 0.0},
        "escalador": {"media": [0.0, 0.0], "escala": [1.0, 1.0], "filas_ajuste": 1},
        "corridas": corridas or {"train": [], "val": [], "test": []},
    }


def _entrenar(modelo, x, y, pasos=250, semilla=0):
    import torch

    torch.manual_seed(semilla)
    optimizador = torch.optim.Adam(modelo.parameters(), lr=0.02)
    perdida = torch.nn.CrossEntropyLoss()
    x_t, y_t = torch.from_numpy(x.astype(np.float32)), torch.from_numpy(y)
    modelo.train()
    for _ in range(pasos):
        optimizador.zero_grad()
        perdida(modelo(x_t), y_t).backward()
        optimizador.step()
    modelo.eval()
    return modelo


def serie_etapa1(clase: str, filas: int = 40, semilla: int = 0) -> np.ndarray:
    """Serie cruda (filas, 26): ruido pequeño y, según la clase, una rampa en la ventana final."""
    generador = np.random.default_rng(semilla)
    serie = 0.2 * generador.standard_normal((filas, 26))
    rampa = np.linspace(0.0, -3.0, min(VENTANA, filas))
    if clase == "LOCA":
        serie[-len(rampa):, IDX["P"]] += rampa
    elif clase == "TRANS":
        serie[-len(rampa):, IDX["WFWA"]] += rampa
    return serie


@lru_cache(maxsize=1)
def clasificador_etapa1():
    """Clasificador de Etapa 1 pequeño y determinista (entrena en un par de segundos)."""
    from clasificador_etapa1.modelo import BiLSTMEtapa1
    from clasificador_etapa1.muestras import ventanas
    from clasificador_etapa1.prediccion import Clasificador

    x, y = [], []
    for etiqueta, clase in enumerate(FAMILIAS):
        for semilla in range(30):
            serie = serie_etapa1(clase, 40, semilla + 100 * etiqueta)
            x.append(ventanas(serie.astype(np.float32), np.array([len(serie) - 1]))[0])
            y.append(etiqueta)
    modelo = BiLSTMEtapa1(26, 8, 1, 0.0, 3)
    _entrenar(modelo, np.stack(x), np.array(y, dtype=np.int64))
    return Clasificador(modelo, configuracion_etapa1())


def serie_etapa2(rama: str, filas: int = 40, semilla: int = 0) -> np.ndarray:
    """Serie cruda (filas, 2) de PWR y PWNT: en LOCA la potencia térmica sube en la ventana final."""
    generador = np.random.default_rng(semilla)
    serie = 0.05 * generador.standard_normal((filas, 2))
    if rama == "LOCA":
        serie[:, 0] += np.concatenate([np.zeros(filas - 30), np.linspace(0.0, 2.0, 30)])
    return serie


@lru_cache(maxsize=1)
def clasificador_etapa2():
    from clasificador_etapa1.modelo import BiLSTMEtapa1
    from clasificador_etapa1.muestras import ventanas
    from clasificador_etapa2.canales import desviacion_pico
    from clasificador_etapa2.prediccion import Clasificador

    x, y = [], []
    for etiqueta, rama in enumerate(RAMAS):
        for semilla in range(30):
            serie = serie_etapa2(rama, 40, semilla + 100 * etiqueta)
            canales = np.column_stack([desviacion_pico(serie[:, i]) for i in range(2)])
            x.append(ventanas(canales.astype(np.float32), np.array([len(canales) - 1]))[0])
            y.append(etiqueta)
    modelo = BiLSTMEtapa1(2, 8, 1, 0.0, 2)
    _entrenar(modelo, np.stack(x), np.array(y, dtype=np.int64))
    return Clasificador(modelo, configuracion_etapa2())


def corrida_norm(rid: str, semilla: int, nivel: float = 1.0, clase: str = "NORM") -> Corrida:
    """Corrida usable con 300 filas y 33 variables; las 26 de entrada valen `nivel` más ruido pequeño."""
    corrida = Corrida(rid, clase, "auto", f"auto/{rid}_{clase}/plotdata.csv", estado="usable")
    generador = np.random.default_rng(semilla)
    corrida.filas = PASOS
    corrida.paso_segundos = 1
    corrida.serie = nivel + 0.01 * generador.standard_normal((PASOS, len(VARIABLES)))
    return corrida


def corridas_integracion():
    """Corridas NORM (entrenamiento y validación) y de prueba (NORM, LOCA, LOCAC, ATWS) de 300 filas."""
    corridas = [corrida_norm(f"R{n}", n, nivel=0.0) for n in (31, 32, 33, 34, 61)]
    inicios = {c.id: None for c in corridas}
    for rid, clase, inicio in (("R63", "LOCA", 40.0), ("R64", "LOCAC", 50.0), ("R65", "ATWS", 60.0)):
        corrida = corrida_norm(rid, int(rid[1:]), nivel=0.0, clase=clase)
        generador = np.random.default_rng(int(rid[1:]))
        corrida.serie = 0.2 * generador.standard_normal(corrida.serie.shape)
        if clase in ("LOCA", "LOCAC"):
            corrida.serie[:, IDX["P"]] += np.clip(np.arange(300) - inicio, 0, 30) * (-0.1)
        corridas.append(corrida)
        inicios[rid] = inicio
    return corridas, inicios


LISTAS_INTEGRACION = {"train": ["R31", "R32", "R33"], "val": ["R34"], "test": ["R61", "R63", "R64", "R65"]}


def series_etapa2_integracion(corridas, inicios):
    series = {}
    for c in corridas:
        if c.clase in ("LOCA", "LOCAC"):
            s = 0.05 * np.random.default_rng(int(c.id[1:])).standard_normal((300, 2))
            if c.clase == "LOCA":
                s[:, 0] += np.clip(np.arange(300) - inicios[c.id], 0, 30) * 0.07
            series[c.id] = s
    return series


def guardar_modelos(raiz, listas=None):
    """Escribe `modelo.pt` y `modelo.json` de las dos etapas sintéticas en `raiz/etapa1` y `raiz/etapa2`."""
    import json

    import torch

    listas = listas or LISTAS_INTEGRACION
    rutas = []
    for nombre, clasificador, configuracion in (
        ("etapa1", clasificador_etapa1(), configuracion_etapa1(listas)),
        ("etapa2", clasificador_etapa2(), configuracion_etapa2(listas)),
    ):
        carpeta = raiz / nombre
        carpeta.mkdir(parents=True)
        torch.save(clasificador.modelo.state_dict(), carpeta / "modelo.pt")
        (carpeta / "modelo.json").write_text(json.dumps(configuracion), encoding="utf-8")
        rutas.append(carpeta)
    return rutas


def shapley_exacto(juego) -> np.ndarray:
    """Valores de Shapley por enumeración de todas las coaliciones (solo para pocos jugadores)."""
    from math import factorial

    m = juego.jugadores_n
    valores = {}
    for tamano in range(m + 1):
        for conjunto in itertools.combinations(range(m), tamano):
            z = np.zeros((1, m))
            z[0, list(conjunto)] = 1.0
            valores[conjunto] = float(juego.valor(z)[0])
    phi = np.zeros(m)
    for j in range(m):
        resto = [i for i in range(m) if i != j]
        for tamano in range(m):
            for conjunto in itertools.combinations(resto, tamano):
                peso = factorial(tamano) * factorial(m - tamano - 1) / factorial(m)
                con = tuple(sorted(conjunto + (j,)))
                phi[j] += peso * (valores[con] - valores[conjunto])
    return phi
