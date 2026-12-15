"""Fixtures sintéticos completos para pruebas de la consola del operador bilingüe (017)."""
from types import SimpleNamespace

import numpy as np
import pytest

from clasificador_etapa1.config import FAMILIAS, UMBRAL
from clasificador_etapa1.entrenamiento import entrenar as entrenar_e1
from clasificador_etapa1.muestras import construir_muestras
from clasificador_etapa1.prediccion import Clasificador as ClasificadorEtapa1
from estimador_termico.caracteristicas import (
    ajustar_escalador,
    aplicar_escalador,
    extraer_caracteristicas_causales,
    extraer_objetivos,
    transformar_objetivos,
)
from estimador_termico.config import CAPAS_OCULTAS, DNBR_PISO_FISICO, PCT_PISO_FISICO
from estimador_termico.entrenamiento import entrenar as entrenar_term
from estimador_termico.prediccion import EstimadorTermico
from preparacion_pwr3l.config import CONJUNTOS, PASOS, VARIABLES, VARIABLES_ENTRADA
from preparacion_pwr3l.descubrimiento import GEMELA_DE, Corrida
from preparacion_pwr3l.grupos import formar_grupos
from preparacion_pwr3l.particion import repartir

COL = {v: i for i, v in enumerate(VARIABLES)}
GEMELAS = [("R21", "R59"), ("R22", "R60"), ("R23", "R61"), ("R24", "R62")]


def _serie_pwr3l_sintetica(clase: str, inicio, semilla: int) -> np.ndarray:
    rng = np.random.default_rng(semilla)
    serie = 100.0 + 0.05 * rng.standard_normal((PASOS, len(VARIABLES)))
    serie[:, COL["P"]] = 155.0 + 0.05 * rng.standard_normal(PASOS)
    serie[:, COL["LVPZ"]] = 60.0 + 0.05 * rng.standard_normal(PASOS)
    serie[:, COL["PWNT"]] = 100.0 + 0.05 * rng.standard_normal(PASOS)
    serie[:, COL["DNBR"]] = 2.4 + 0.02 * rng.standard_normal(PASOS)
    serie[:, COL["TPCT"]] = 330.0 + 0.2 * rng.standard_normal(PASOS)

    if inicio is not None:
        t = np.arange(PASOS, dtype=float)
        activo = t >= float(inicio)
        trans = np.maximum(0.0, t - float(inicio))
        if clase in ("LOCA", "LOCAC"):
            serie[activo, COL["P"]] -= np.minimum(55.0, 1.2 * trans[activo])
            serie[activo, COL["LVPZ"]] -= np.minimum(40.0, 0.8 * trans[activo])
            serie[activo, COL["PWNT"]] -= np.minimum(80.0, 2.5 * trans[activo])
            serie[activo, COL["DNBR"]] = np.clip(2.4 - 0.04 * trans[activo] + 0.002 * trans[activo] ** 2, 1.1, 20.0)
            serie[activo, COL["TPCT"]] = np.clip(330.0 + 3.0 * trans[activo], 330.0, 620.0)
        elif clase in ("ATWS", "TRIP_OK"):
            serie[activo, COL["TAVG"]] += np.minimum(15.0, 0.3 * trans[activo])
            serie[activo, COL["PWNT"]] += np.minimum(25.0, 0.5 * trans[activo])
            serie[activo, COL["DNBR"]] = np.clip(2.4 - 0.02 * trans[activo], 1.2, 5.0)
            serie[activo, COL["TPCT"]] = np.clip(330.0 + 2.5 * trans[activo], 330.0, 580.0)
    return serie


def _corrida(rid: str, clase: str, inicio, semilla: int, area=None) -> Corrida:
    c = Corrida(rid, clase, "auto", f"auto/{rid}_{clase}/plotdata.csv", area=area, estado="usable")
    c.gemela = GEMELA_DE.get(rid)
    c.filas = PASOS
    c.paso_segundos = 1
    c.serie = _serie_pwr3l_sintetica(clase, inicio, semilla)
    return c


@pytest.fixture
def entorno_consola():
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

    reparto = repartir(formar_grupos(corridas), semilla=42)
    n_in = len(VARIABLES_ENTRADA)

    # 1. Clasificador Etapa 1 rápido
    x_tr = np.stack([c.serie[:, :n_in] for c in reparto.corridas["train"]])
    m1 = x_tr.reshape(-1, n_in).mean(axis=0)
    s1 = np.maximum(x_tr.reshape(-1, n_in).std(axis=0), 1e-6)
    series_e1 = {c.id: ((c.serie[:, :n_in] - m1) / s1).astype(np.float32) for c in corridas}
    muestras_e1 = {
        k: construir_muestras(reparto.corridas[k], series_e1, inicios, entrenamiento=(k == "train"))
        for k in CONJUNTOS
    }
    hp1 = {"unidades": 8, "capas": 1, "dropout": 0.0, "lr": 1e-2, "weight_decay": 0.0, "lote": 256, "epocas": 4, "paciencia": 3}
    res1 = entrenar_e1(muestras_e1["train"], muestras_e1["val"], hp1, semilla=42)
    cfg1 = {
        "familias": list(FAMILIAS),
        "variables": list(VARIABLES_ENTRADA),
        "umbral": UMBRAL,
        "escalador": {"media": m1.tolist(), "escala": s1.tolist(), "filas_ajuste": int(x_tr.shape[0] * x_tr.shape[1])},
        "corridas": {k: [c.id for c in reparto.corridas[k]] for k in CONJUNTOS},
        "hiperparametros": hp1,
    }
    etapa1 = ClasificadorEtapa1(res1.modelo, cfg1)

    # 2. Estimador térmico rápido
    x_cau_tr = np.vstack([extraer_caracteristicas_causales(c.serie[:, :n_in]) for c in reparto.corridas["train"]])
    y_tr_fis = np.vstack([extraer_objetivos(c.serie) for c in reparto.corridas["train"]])
    y_tr_log = transformar_objetivos(y_tr_fis, modo_dnbr="log")
    ex = ajustar_escalador(x_cau_tr, piso_std=1e-2)
    ey = ajustar_escalador(y_tr_log, piso_std=1e-6)

    x_cau_va = np.vstack([extraer_caracteristicas_causales(c.serie[:, :n_in]) for c in reparto.corridas["val"]])
    y_va_log = transformar_objetivos(np.vstack([extraer_objetivos(c.serie) for c in reparto.corridas["val"]]), modo_dnbr="log")

    hp_term = {
        "capas_ocultas": list(CAPAS_OCULTAS),
        "dropout": 0.0,
        "lr": 1e-3,
        "weight_decay": 1e-4,
        "lote": 512,
        "epocas": 2,
        "paciencia": 2,
        "lambda_pinn": 0.1,
    }
    res_t = entrenar_term(
        aplicar_escalador(ex, x_cau_tr),
        aplicar_escalador(ey, y_tr_log, clip=None),
        aplicar_escalador(ex, x_cau_va),
        aplicar_escalador(ey, y_va_log, clip=None),
        ey,
        modo_dnbr="log",
        hiperparametros=hp_term,
        semilla=42,
    )
    cfg_t = {
        "modo_dnbr": "log",
        "variables_entrada": list(VARIABLES_ENTRADA),
        "dimension_caracteristicas": 130,
        "dnbr_piso_fisico": DNBR_PISO_FISICO,
        "pct_piso_fisico": PCT_PISO_FISICO,
        "hiperparametros": hp_term,
        "escalador_x": {"media": ex.media.tolist(), "escala": ex.escala.tolist(), "filas_ajuste": ex.filas_ajuste},
        "escalador_y": {"media": ey.media.tolist(), "escala": ey.escala.tolist(), "filas_ajuste": ey.filas_ajuste},
    }
    estimador = EstimadorTermico(res_t.modelo, cfg_t)

    return SimpleNamespace(
        corridas=corridas,
        reparto=reparto,
        inicios=inicios,
        etapa1=etapa1,
        estimador=estimador,
    )
