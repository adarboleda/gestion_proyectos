"""Red FNN-SELU, escalado y entrenamiento (research.md R2, R3, R7; FR-004, FR-005).

Cada capa oculta es Linear(ancho) + SELU, con la inicialización LeCun normal (desviación √(1/fan_in),
sesgos en cero) que la autonormalización de SELU requiere; la salida es lineal (DNBR y PCT
estandarizados). El escalador se ajusta solo con las corridas que recibe `entrenar`.
"""
import math
import time
from dataclasses import dataclass
from typing import List

import numpy as np
import torch
from torch import nn

from busqueda_fnn.caracteristicas import apilar, entradas
from busqueda_fnn.config import (
    DESV_MIN_X,
    DESV_MIN_Y,
    LIMITES_DNBR,
    LOTE,
    N_ENTRADAS,
    N_SALIDAS,
    RECORTE_X,
    TASA_APRENDIZAJE,
    Configuracion,
)


def construir_red(ancho: int, profundidad: int, entradas_red: int = N_ENTRADAS, salidas: int = N_SALIDAS) -> nn.Sequential:
    capas: List[nn.Module] = []
    anterior = entradas_red
    for _ in range(profundidad):
        capas += [nn.Linear(anterior, ancho), nn.SELU()]
        anterior = ancho
    capas.append(nn.Linear(anterior, salidas))
    red = nn.Sequential(*capas)
    for capa in red:
        if isinstance(capa, nn.Linear):
            nn.init.normal_(capa.weight, mean=0.0, std=math.sqrt(1.0 / capa.in_features))
            nn.init.zeros_(capa.bias)
    return red


@dataclass
class Escalador:
    media_x: np.ndarray
    desv_x: np.ndarray
    media_y: np.ndarray
    desv_y: np.ndarray
    n_filas: int

    @classmethod
    def ajustar(cls, x: np.ndarray, y: np.ndarray) -> "Escalador":
        with np.errstate(invalid="ignore", over="ignore"):
            return cls(x.mean(axis=0), np.maximum(x.std(axis=0), DESV_MIN_X),
                       y.mean(axis=0), y.std(axis=0) + DESV_MIN_Y, len(x))

    def escalar_x(self, x: np.ndarray) -> np.ndarray:
        with np.errstate(invalid="ignore", over="ignore"):
            return np.clip((x - self.media_x) / self.desv_x, -RECORTE_X, RECORTE_X).astype(np.float32)

    def escalar_y(self, y: np.ndarray) -> np.ndarray:
        with np.errstate(invalid="ignore", over="ignore"):
            return ((y - self.media_y) / self.desv_y).astype(np.float32)

    def desescalar_y(self, y: np.ndarray) -> np.ndarray:
        return y.astype(float) * self.desv_y + self.media_y


@dataclass
class Estimador:
    configuracion: Configuracion
    red: nn.Sequential
    escalador: Escalador
    estado: str  # "completado" o "fallido"
    segundos: float


def entrenar(corridas: List, configuracion: Configuracion, epocas: int, semilla: int,
             lote: int = LOTE, tasa: float = TASA_APRENDIZAJE) -> Estimador:
    """Entrena la configuración con las corridas dadas (Adam, MSE, lotes barajados con la semilla)."""
    inicio = time.perf_counter()
    x, y, _ = apilar(corridas)
    escalador = Escalador.ajustar(x, y)
    xs, ys = escalador.escalar_x(x), escalador.escalar_y(y)
    torch.manual_seed(semilla)
    red = construir_red(configuracion.ancho, configuracion.profundidad)
    estado = "completado"
    if not (np.isfinite(xs).all() and np.isfinite(ys).all()):
        estado = "fallido"
    else:
        tx, ty = torch.from_numpy(xs), torch.from_numpy(ys)
        optimizador = torch.optim.Adam(red.parameters(), lr=tasa)
        perdida_fn = nn.MSELoss()
        generador = torch.Generator().manual_seed(semilla)
        red.train()
        for _ in range(epocas):
            orden = torch.randperm(len(tx), generator=generador)
            for desde in range(0, len(tx), lote):
                indices = orden[desde:desde + lote]
                optimizador.zero_grad()
                perdida = perdida_fn(red(tx[indices]), ty[indices])
                if not torch.isfinite(perdida):
                    estado = "fallido"
                    break
                perdida.backward()
                optimizador.step()
            if estado == "fallido":
                break
    red.eval()
    return Estimador(configuracion, red, escalador, estado, time.perf_counter() - inicio)


def predecir(estimador: Estimador, corrida) -> np.ndarray:
    """Predicción (pasos, 2) en unidades físicas: DNBR acotado a [1, 5] y PCT en °C."""
    x = estimador.escalador.escalar_x(entradas(corrida))
    with torch.no_grad():
        salida = estimador.red(torch.from_numpy(x)).numpy()
    y = estimador.escalador.desescalar_y(salida)
    y[:, 0] = np.clip(y[:, 0], *LIMITES_DNBR)
    return y
