"""Arquitectura FNN-SELU de 7 capas con inicialización LeCun normal (012)."""
import math
from typing import Sequence

import torch
import torch.nn as nn

from estimador_termico.config import CAPAS_OCULTAS


class FNNSELUTermica(nn.Module):
    """Red neuronal prealimentada auto-normalizada (6 ocultas SELU + 1 lineal de salida)."""

    def __init__(
        self,
        entradas: int = 130,
        capas_ocultas: Sequence[int] = CAPAS_OCULTAS,
        salidas: int = 2,
        dropout: float = 0.0,
    ):
        super().__init__()
        ocultas = list(capas_ocultas)
        if len(ocultas) != 6:
            raise ValueError(
                f"La FNN-SELU requiere exactamente 6 capas ocultas (7 capas totales); recibido {ocultas}."
            )
        self.entradas = int(entradas)
        self.capas_ocultas = ocultas
        self.salidas = int(salidas)
        self.dropout = float(dropout)

        capas = []
        dim_in = self.entradas
        for dim_h in ocultas:
            capas.append(nn.Linear(dim_in, dim_h))
            capas.append(nn.SELU())
            if self.dropout > 0.0:
                capas.append(nn.AlphaDropout(p=self.dropout))
            dim_in = dim_h
        capas.append(nn.Linear(dim_in, self.salidas))
        self.red = nn.Sequential(*capas)
        self._inicializar_lecun()

    def _inicializar_lecun(self) -> None:
        """Inicialización LeCun normal: Normal(0, sqrt(1 / fan_in)) y sesgos en 0."""
        for modulo in self.modules():
            if isinstance(modulo, nn.Linear):
                fan_in = modulo.weight.shape[1]
                std = math.sqrt(1.0 / fan_in)
                nn.init.normal_(modulo.weight, mean=0.0, std=std)
                nn.init.zeros_(modulo.bias)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.red(x)
