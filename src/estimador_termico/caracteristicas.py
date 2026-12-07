"""Extracción causal de características (130), transformación log/acotada de objetivos y escalado."""
from dataclasses import dataclass
from typing import Optional

import numpy as np

from estimador_termico.config import (
    DNBR_ACOTADO,
    DNBR_EPS,
    DNBR_LOG_MAX,
    DNBR_LOG_MIN,
    MODO_DNBR_DEFECTO,
    MODOS_DNBR,
    PISO_STD_ENTRADA,
)
from preparacion_pwr3l.config import VARIABLES_ENTRADA, VARIABLES_MARGEN

INDICE_DNBR = len(VARIABLES_ENTRADA) + VARIABLES_MARGEN.index("DNBR")
INDICE_TPCT = len(VARIABLES_ENTRADA) + VARIABLES_MARGEN.index("TPCT")


@dataclass(frozen=True)
class EscaladorTermico:
    """Parámetros de normalización ajustados exclusivamente sobre entrenamiento."""

    media: np.ndarray
    escala: np.ndarray
    filas_ajuste: int


def validar_modo_dnbr(modo_dnbr: str) -> str:
    if modo_dnbr not in MODOS_DNBR:
        raise ValueError(f"Modo DNBR inválido '{modo_dnbr}'. Opciones válidas: {MODOS_DNBR}.")
    return modo_dnbr


def extraer_caracteristicas_causales(serie_entrada: np.ndarray) -> np.ndarray:
    """Extrae 130 características causales desde una serie (T, 26).

    Para cada paso t calcula:
      - valores relativos respecto al instante inicial x[0] (26)
      - media acumulada en [0..t] (26)
      - máximo acumulado en [0..t] (26)
      - mínimo acumulado en [0..t] (26)
      - desviación estándar acumulada en [0..t] (26)
    """
    arr = np.asarray(serie_entrada, dtype=np.float64)
    if arr.ndim != 2 or arr.shape[1] != len(VARIABLES_ENTRADA):
        raise ValueError(
            f"Se esperaba arreglo (T, {len(VARIABLES_ENTRADA)}) de entradas; recibido {arr.shape}."
        )
    if len(arr) == 0:
        raise ValueError("La serie de entrada no puede estar vacía.")
    if not np.all(np.isfinite(arr)):
        raise ValueError("La serie de entrada contiene valores no finitos (NaN o inf).")

    rel = arr - arr[0:1]
    n = len(rel)
    conteo = np.arange(1, n + 1, dtype=np.float64)[:, None]
    suma = np.cumsum(rel, axis=0)
    media = suma / conteo
    cmax = np.maximum.accumulate(rel, axis=0)
    cmin = np.minimum.accumulate(rel, axis=0)
    var = np.maximum(np.cumsum(rel ** 2, axis=0) / conteo - media ** 2, 0.0)
    std = np.sqrt(var)

    return np.hstack([rel, media, cmax, cmin, std]).astype(np.float32)


def extraer_objetivos(serie_completa: np.ndarray) -> np.ndarray:
    """Extrae [DNBR, PCT] en unidades físicas reales desde una serie PWR 3L (T, 33)."""
    arr = np.asarray(serie_completa, dtype=np.float64)
    if arr.ndim != 2 or arr.shape[1] <= max(INDICE_DNBR, INDICE_TPCT):
        raise ValueError(f"Serie completa con columnas insuficientes: {arr.shape}.")
    objetivos = np.stack([arr[:, INDICE_DNBR], arr[:, INDICE_TPCT]], axis=1).astype(np.float32)
    if not np.all(np.isfinite(objetivos)):
        raise ValueError("Los objetivos DNBR/TPCT contienen valores no finitos.")
    return objetivos


def transformar_objetivos(y_fisico: np.ndarray, modo_dnbr: str = MODO_DNBR_DEFECTO) -> np.ndarray:
    """Transforma DNBR según `log` o `acotado` antes de estandarizar; PCT permanece en °C."""
    validar_modo_dnbr(modo_dnbr)
    arr = np.asarray(y_fisico, dtype=np.float64)
    dnbr = arr[..., 0]
    pct = arr[..., 1]
    if modo_dnbr == "log":
        dnbr_t = np.log(np.maximum(dnbr, DNBR_EPS))
    else:
        dnbr_t = np.clip(dnbr, DNBR_ACOTADO[0], DNBR_ACOTADO[1])
    return np.stack([dnbr_t, pct], axis=-1).astype(np.float32)


def invertir_objetivos(y_transformado: np.ndarray, modo_dnbr: str = MODO_DNBR_DEFECTO) -> np.ndarray:
    """Invierte la transformación a unidades físicas garantizando DNBR > 0 en ambos modos."""
    validar_modo_dnbr(modo_dnbr)
    arr = np.asarray(y_transformado, dtype=np.float64)
    dnbr_t = arr[..., 0]
    pct = arr[..., 1]
    if modo_dnbr == "log":
        dnbr_fis = np.exp(np.clip(dnbr_t, DNBR_LOG_MIN, DNBR_LOG_MAX))
    else:
        dnbr_fis = np.clip(dnbr_t, DNBR_ACOTADO[0], DNBR_ACOTADO[1])
    return np.stack([dnbr_fis, pct], axis=-1).astype(np.float32)


def ajustar_escalador(datos: np.ndarray, piso_std: float = PISO_STD_ENTRADA) -> EscaladorTermico:
    """Ajusta media y desviación estándar sobre un conjunto de entrenamiento 2D (N, D)."""
    arr = np.asarray(datos, dtype=np.float64)
    if arr.ndim != 2 or len(arr) == 0:
        raise ValueError(f"Se esperaba matriz 2D no vacía para ajustar el escalador; recibido {arr.shape}.")
    media = arr.mean(axis=0).astype(np.float32)
    escala = np.maximum(arr.std(axis=0), piso_std).astype(np.float32)
    return EscaladorTermico(media=media, escala=escala, filas_ajuste=len(arr))


def aplicar_escalador(
    escalador: EscaladorTermico,
    datos: np.ndarray,
    clip: Optional[float] = 10.0,
) -> np.ndarray:
    """Normaliza `datos` con parámetros ya ajustados y recorte opcional para estabilidad."""
    arr = (np.asarray(datos, dtype=np.float32) - escalador.media) / escalador.escala
    if clip is not None:
        arr = np.clip(arr, -float(clip), float(clip))
    return arr.astype(np.float32)
