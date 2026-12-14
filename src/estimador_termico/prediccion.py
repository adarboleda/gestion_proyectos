"""Carga e inferencia consultiva del estimador térmico FNN-SELU (012)."""
import json
from pathlib import Path
from typing import Dict

import numpy as np
import torch

from estimador_termico.caracteristicas import (
    EscaladorTermico,
    aplicar_escalador,
    extraer_caracteristicas_causales,
    invertir_objetivos,
)
from estimador_termico.config import AVISO, PISO_STD_ENTRADA
from estimador_termico.modelo import FNNSELUTermica


class EstimadorTermico:
    """Envoltorio consultivo para estimar DNBR(t) y PCT(t) desde 26 entradas crudas PWR 3L."""

    def __init__(self, modelo: FNNSELUTermica, configuracion: Dict):
        self.modelo = modelo
        self.configuracion = configuracion
        self.modo_dnbr = configuracion["modo_dnbr"]
        self.aviso = configuracion.get("aviso", AVISO)
        ex = configuracion["escalador_x"]
        ey = configuracion["escalador_y"]
        self.escalador_x = EscaladorTermico(
            media=np.asarray(ex["media"], dtype=np.float32),
            escala=np.asarray(ex["escala"], dtype=np.float32),
            filas_ajuste=int(ex["filas_ajuste"]),
        )
        self.escalador_y = EscaladorTermico(
            media=np.asarray(ey["media"], dtype=np.float32),
            escala=np.asarray(ey["escala"], dtype=np.float32),
            filas_ajuste=int(ey["filas_ajuste"]),
        )

    def estimar(self, serie_entrada: np.ndarray) -> Dict[str, object]:
        """Estima DNBR(t) > 0 y PCT(t) (°C) sobre una serie (T, 26) en unidades crudas."""
        feat = extraer_caracteristicas_causales(serie_entrada)
        x_esc = aplicar_escalador(self.escalador_x, feat, clip=10.0)
        self.modelo.eval()
        with torch.no_grad():
            pred_norm = self.modelo(torch.from_numpy(x_esc)).numpy()
        pred_trans = pred_norm * self.escalador_y.escala + self.escalador_y.media
        pred_fis = invertir_objetivos(pred_trans, modo_dnbr=self.modo_dnbr)
        return {
            "dnbr": pred_fis[:, 0].astype(np.float32),
            "pct": pred_fis[:, 1].astype(np.float32),
            "modo_dnbr": self.modo_dnbr,
            "aviso": self.aviso,
        }


def cargar(ruta) -> EstimadorTermico:
    """Carga `modelo.pt` y `modelo.json` publicados por `entrenar-estimador-termico`."""
    ruta = Path(ruta)
    configuracion = json.loads((ruta / "modelo.json").read_text(encoding="utf-8"))
    hp = configuracion["hiperparametros"]
    modelo = FNNSELUTermica(
        entradas=int(configuracion.get("dimension_caracteristicas", 130)),
        capas_ocultas=hp["capas_ocultas"],
        salidas=2,
        dropout=float(hp.get("dropout", 0.0)),
    )
    modelo.load_state_dict(torch.load(ruta / "modelo.pt", weights_only=True))
    modelo.eval()
    return EstimadorTermico(modelo, configuracion)
