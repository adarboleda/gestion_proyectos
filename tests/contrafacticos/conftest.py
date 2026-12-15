"""Corridas sintéticas y clasificadores compatibles con Etapa 1 para pruebas de contrafácticos (016)."""
from types import SimpleNamespace

import numpy as np
import pytest
import torch
from torch import nn

from clasificador_etapa1.config import FAMILIAS, UMBRAL
from clasificador_etapa1.entrenamiento import entrenar
from clasificador_etapa1.muestras import construir_muestras
from clasificador_etapa1.prediccion import Clasificador
from preparacion_pwr3l.config import CONJUNTOS, PASOS, VARIABLES, VARIABLES_ENTRADA
from preparacion_pwr3l.descubrimiento import GEMELA_DE, Corrida
from preparacion_pwr3l.grupos import formar_grupos
from preparacion_pwr3l.particion import repartir

COL = {v: i for i, v in enumerate(VARIABLES_ENTRADA)}
GEMELAS = [("R21", "R59"), ("R22", "R60"), ("R23", "R61"), ("R24", "R62")]


def _serie_sintetica(clase: str, inicio, semilla: int) -> np.ndarray:
    rng = np.random.default_rng(semilla)
    serie = 100.0 + 0.05 * rng.standard_normal((PASOS, len(VARIABLES)))
    # Valores nominales realistas para algunas variables del catálogo
    serie[:, COL["P"]] = 155.0 + 0.05 * rng.standard_normal(PASOS)
    serie[:, COL["TAVG"]] = 305.0 + 0.05 * rng.standard_normal(PASOS)
    serie[:, COL["LVCR"]] = 5.0 + 0.01 * rng.standard_normal(PASOS)
    serie[:, COL["PWNT"]] = 100.0 + 0.05 * rng.standard_normal(PASOS)

    if inicio is None:
        return serie

    t = np.arange(PASOS, dtype=float)
    activo = t >= float(inicio)
    trans = np.maximum(0.0, t - float(inicio))
    if clase in ("LOCA", "LOCAC"):
        serie[activo, COL["P"]] -= np.minimum(40.0, 0.8 * trans[activo])
        serie[activo, COL["LVCR"]] -= np.minimum(2.0, 0.04 * trans[activo])
        serie[activo, COL["PRB"]] += np.minimum(2.0, 0.05 * trans[activo])
    elif clase in ("ATWS", "TRIP_OK"):
        serie[activo, COL["TAVG"]] += np.minimum(15.0, 0.3 * trans[activo])
        serie[activo, COL["PWNT"]] += np.minimum(25.0, 0.5 * trans[activo])
        serie[activo, COL["PSGA"]] += np.minimum(12.0, 0.25 * trans[activo])
    return serie


def _corrida(rid: str, clase: str, inicio, semilla: int, area=None) -> Corrida:
    c = Corrida(rid, clase, "auto", f"auto/{rid}_{clase}/plotdata.csv", area=area, estado="usable")
    c.gemela = GEMELA_DE.get(rid)
    c.filas = PASOS
    c.paso_segundos = 1
    c.serie = _serie_sintetica(clase, inicio, semilla)
    return c


def construir_sinteticas():
    rng = np.random.default_rng(42)
    corridas = []
    inicios = {}
    for n in range(31, 35):
        rid = f"R{n}"
        corridas.append(_corrida(rid, "NORM", None, n))
        inicios[rid] = None

    numero = 200
    for area in (5, 10, 50, 100, 500, 1000):
        for clase in ("LOCA", "LOCAC"):
            rid = f"R{numero}"
            inicio = float(rng.integers(10, 35))
            corridas.append(_corrida(rid, clase, inicio, numero, area=area))
            inicios[rid] = inicio
            numero += 1

    for atws, trip in GEMELAS:
        inicio = float(rng.integers(10, 35))
        for rid, clase in ((atws, "ATWS"), (trip, "TRIP_OK")):
            corridas.append(_corrida(rid, clase, inicio, int(rid[1:])))
            inicios[rid] = inicio

    return corridas, inicios


class ModeloAditivoPorVariables(nn.Module):
    """Modelo determinista sobre la media temporal (N, 30, 26) -> logits (N, 3) para probar k=1,2,3,4."""

    def __init__(self, pesos_por_clase: np.ndarray, sesgos: np.ndarray):
        super().__init__()
        self.register_buffer("pesos", torch.tensor(pesos_por_clase, dtype=torch.float32))  # (3, 26)
        self.register_buffer("sesgos", torch.tensor(sesgos, dtype=torch.float32))          # (3,)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        media_t = x.mean(dim=1)  # (N, 26)
        return media_t @ self.pesos.T + self.sesgos


def crear_clasificador_aditivo(
    corridas_por_conjunto,
    pesos_por_clase: np.ndarray,
    sesgos: np.ndarray,
    umbral: float = UMBRAL,
) -> Clasificador:
    """Crea un `Clasificador` con media/escala reales de train y pesos lineales exactos."""
    n_in = len(VARIABLES_ENTRADA)
    x_train = np.concatenate([c.serie[:, :n_in] for c in corridas_por_conjunto["train"]], axis=0)
    media = x_train.mean(axis=0)
    escala = np.maximum(x_train.std(axis=0), 1e-6)
    modelo = ModeloAditivoPorVariables(pesos_por_clase, sesgos)
    modelo.eval()
    config = {
        "familias": list(FAMILIAS),
        "variables": list(VARIABLES_ENTRADA),
        "umbral": float(umbral),
        "escalador": {"media": media.tolist(), "escala": escala.tolist(), "filas_ajuste": len(x_train)},
        "corridas": {k: [c.id for c in corridas_por_conjunto[k]] for k in CONJUNTOS},
    }
    return Clasificador(modelo, config)


@pytest.fixture
def entorno_sintetico():
    corridas, inicios = construir_sinteticas()
    reparto = repartir(formar_grupos(corridas), semilla=42)
    n_in = len(VARIABLES_ENTRADA)
    x_train = np.stack([c.serie[:, :n_in] for c in reparto.corridas["train"]])
    media = x_train.reshape(-1, n_in).mean(axis=0)
    escala = np.maximum(x_train.reshape(-1, n_in).std(axis=0), 1e-6)
    series = {
        c.id: ((c.serie[:, :n_in] - media) / escala).astype(np.float32)
        for c in corridas
    }
    muestras = {
        conjunto: construir_muestras(reparto.corridas[conjunto], series, inicios, entrenamiento=(conjunto == "train"))
        for conjunto in CONJUNTOS
    }
    hp = {"unidades": 8, "capas": 1, "dropout": 0.0, "lr": 1e-2, "weight_decay": 0.0, "lote": 256, "epocas": 8, "paciencia": 4}
    res = entrenar(muestras["train"], muestras["val"], hp, semilla=42)
    cfg = {
        "familias": list(FAMILIAS),
        "variables": list(VARIABLES_ENTRADA),
        "umbral": UMBRAL,
        "escalador": {"media": media.tolist(), "escala": escala.tolist(), "filas_ajuste": int(x_train.shape[0] * x_train.shape[1])},
        "corridas": {k: [c.id for c in reparto.corridas[k]] for k in CONJUNTOS},
        "hiperparametros": hp,
    }
    clasificador = Clasificador(res.modelo, cfg)
    return SimpleNamespace(
        corridas=corridas,
        reparto=reparto,
        inicios=inicios,
        clasificador=clasificador,
    )
