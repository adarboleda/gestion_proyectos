"""Juego de atribución: el valor de una coalición de sensores es la probabilidad de la clase explicada.

Cada sensor (Etapa 1) o canal (Etapa 2) es un jugador. En una coalición, los jugadores presentes
conservan su ventana real y los ausentes se reemplazan, en toda la ventana, por su valor de referencia
(operación normal). El juego reutiliza el modelo y el escalador guardados sin reentrenarlos.
"""
from typing import Sequence, Tuple

import numpy as np

from clasificador_etapa1.config import TAU_MIN_S
from clasificador_etapa1.muestras import ventanas

LOTE = 512


class Juego:
    """Valor de cada coalición de jugadores para una clase de un clasificador guardado."""

    def __init__(self, modelo, ventana: np.ndarray, referencia: np.ndarray, indice_clase: int, clase: str,
                 jugadores: Sequence[str], instante: int, filas_reales: int, probabilidades: Sequence[float],
                 clases: Sequence[str]):
        self.modelo = modelo
        self.ventana = np.asarray(ventana, dtype=np.float32)  # (30, M) escalada
        self.referencia = np.asarray(referencia, dtype=np.float32)  # (M,) escalada
        self.indice_clase = indice_clase
        self.clase = clase
        self.jugadores: Tuple[str, ...] = tuple(jugadores)
        self.jugadores_n = len(self.jugadores)
        self.instante = instante
        self.filas_reales = filas_reales
        self.clases = tuple(clases)
        self.probabilidades = np.asarray(probabilidades, dtype=np.float64)  # de todas las clases, ventana real
        self._base = None
        self._lleno = None

    def valor(self, coaliciones) -> np.ndarray:
        """Probabilidad de la clase para cada fila de `coaliciones` (n, M) con 1 = sensor presente."""
        import torch

        z = np.atleast_2d(np.asarray(coaliciones, dtype=np.float64))
        if z.shape[1] != self.jugadores_n:
            raise ValueError(f"Se esperaban coaliciones de {self.jugadores_n} jugadores, pero se recibió {z.shape}.")
        salidas = []
        self.modelo.eval()
        with torch.no_grad():
            for inicio in range(0, len(z), LOTE):
                bloque = z[inicio:inicio + LOTE] > 0.5
                x = np.where(bloque[:, None, :], self.ventana[None, :, :], self.referencia[None, None, :])
                logits = self.modelo(torch.from_numpy(x.astype(np.float32)))
                salidas.append(torch.softmax(logits, dim=1)[:, self.indice_clase].numpy().astype(np.float64))
        return np.concatenate(salidas)

    @property
    def valor_base(self) -> float:
        """Probabilidad con todos los jugadores en su referencia."""
        if self._base is None:
            self._base = float(self.valor(np.zeros((1, self.jugadores_n)))[0])
        return self._base

    @property
    def probabilidad(self) -> float:
        """Probabilidad con la ventana real completa."""
        if self._lleno is None:
            self._lleno = float(self.valor(np.ones((1, self.jugadores_n)))[0])
        return self._lleno


def _validar_serie(serie, columnas: int, minimo: int, instante) -> np.ndarray:
    arr = np.asarray(serie, dtype=np.float64)
    if arr.ndim != 2 or arr.shape[1] != columnas:
        raise ValueError(f"Se esperaba una serie de forma (T, {columnas}), pero se recibió {arr.shape}.")
    if instante is not None:
        if instante < 0 or instante >= len(arr):
            raise ValueError(f"El instante {instante} está fuera de la serie de {len(arr)} filas.")
        arr = arr[: instante + 1]
    if arr.shape[0] < minimo:
        raise ValueError(f"Se necesitan al menos {minimo} filas (segundos) de datos; hay {arr.shape[0]}.")
    if not np.all(np.isfinite(arr)):
        raise ValueError("La serie contiene valores no finitos (NaN o infinito).")
    return arr


def _juego(clasificador, escalada: np.ndarray, referencia, clases, jugadores, instante, clase) -> Juego:
    import torch

    x = ventanas(escalada, np.array([len(escalada) - 1]))
    clasificador.modelo.eval()
    with torch.no_grad():
        probabilidades = torch.softmax(clasificador.modelo(torch.from_numpy(x)), dim=1).numpy()[0]
    indice = int(np.argmax(probabilidades)) if clase is None else list(clases).index(clase)
    return Juego(clasificador.modelo, x[0], np.asarray(referencia.escalada, dtype=np.float32), indice,
                 clases[indice], jugadores, instante, min(len(escalada), x.shape[1]), probabilidades, clases)


def juego_etapa1(clasificador, serie, referencia, *, instante=None, clase=None) -> Juego:
    """Juego de la Etapa 1 con la serie (T, 26) cruda hasta el instante actual (o hasta `instante`)."""
    variables = clasificador.configuracion["variables"]
    arr = _validar_serie(serie, len(variables), TAU_MIN_S, instante)
    escalada = ((arr - clasificador.media) / clasificador.escala).astype(np.float32)
    return _juego(clasificador, escalada, referencia, list(clasificador.familias), variables, len(arr) - 1, clase)


def juego_etapa2(clasificador, serie, referencia, *, instante=None, clase=None) -> Juego:
    """Juego de la Etapa 2 con la serie (T, 2) cruda de PWR y PWNT; los jugadores son los canales pico."""
    from clasificador_etapa2.canales import desviacion_pico

    canales = clasificador.canales
    arr = _validar_serie(serie, len(canales), 1, instante)
    pico = np.column_stack([desviacion_pico(arr[:, i]) for i in range(len(canales))])
    escalada = ((pico - clasificador.media) / clasificador.escala).astype(np.float32)
    return _juego(clasificador, escalada, referencia, list(clasificador.clases), canales, len(arr) - 1, clase)
