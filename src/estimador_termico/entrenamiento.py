"""Entrenamiento determinista de FNN-SELU con penalización física, tiempo por época y hardware."""
import copy
import os
import platform
import random
import time
from dataclasses import dataclass, field
from typing import Dict, List

import numpy as np
import torch
from torch import nn

from estimador_termico.caracteristicas import EscaladorTermico, validar_modo_dnbr
from estimador_termico.config import (
    CAPAS_OCULTAS,
    DNBR_LOG_MAX,
    DNBR_PISO_FISICO,
    PCT_PISO_FISICO,
    PESO_PINN_PCT,
)
from estimador_termico.modelo import FNNSELUTermica


@dataclass(eq=False)
class MuestrasTermicas:
    """Muestras preparadas por conjunto para entrenamiento y evaluación física."""

    x: np.ndarray
    y_norm: np.ndarray
    x_por_corrida: Dict[str, np.ndarray] = field(default_factory=dict)
    y_fisico_por_corrida: Dict[str, np.ndarray] = field(default_factory=dict)
    clases_por_corrida: Dict[str, str] = field(default_factory=dict)


@dataclass(eq=False)
class ResultadoEntrenamiento:
    """Salida del entrenamiento: modelo en mejor época, historial con tiempos y hardware."""

    modelo: FNNSELUTermica
    historial: List[Dict[str, float]]
    mejor_epoca: int
    mejor_val_mse: float
    tiempos: Dict[str, float]
    hardware: Dict[str, object]


def fijar_semilla(semilla: int) -> None:
    random.seed(semilla)
    np.random.seed(semilla)
    torch.manual_seed(semilla)
    torch.use_deterministic_algorithms(True)


def detectar_hardware(dispositivo: str = "cpu") -> Dict[str, object]:
    """Recopila metadatos reales de CPU/GPU, núcleos, hilos de PyTorch y versiones."""
    gpu_info = None
    if dispositivo != "cpu" and torch.cuda.is_available():
        idx = torch.cuda.current_device()
        props = torch.cuda.get_device_properties(idx)
        gpu_info = {
            "nombre": props.name,
            "memoria_gb": round(props.total_memory / (1024 ** 3), 2),
        }
    return {
        "dispositivo": dispositivo,
        "cpu_nombre": platform.processor() or platform.machine() or "desconocida",
        "nucleos_logicos": os.cpu_count() or 1,
        "hilos_torch": int(torch.get_num_threads()),
        "so": f"{platform.system()} {platform.release()}",
        "python": platform.python_version(),
        "torch": torch.__version__,
        "gpu": gpu_info,
    }


def perdida_pinn(
    pred_norm: torch.Tensor,
    media_y: torch.Tensor,
    escala_y: torch.Tensor,
    modo_dnbr: str,
    lambda_pinn: float,
) -> torch.Tensor:
    """Penalización física en unidades reales: DNBR >= 1.0 y PCT >= 100.0 °C."""
    validar_modo_dnbr(modo_dnbr)
    if lambda_pinn <= 0.0:
        return torch.tensor(0.0, dtype=pred_norm.dtype, device=pred_norm.device)

    pred_trans = pred_norm * escala_y + media_y
    dnbr_trans = pred_trans[..., 0]
    pct_fisico = pred_trans[..., 1]

    if modo_dnbr == "log":
        dnbr_fisico = torch.exp(torch.clamp(dnbr_trans, max=DNBR_LOG_MAX))
    else:
        dnbr_fisico = dnbr_trans

    viol_dnbr = torch.relu(DNBR_PISO_FISICO - dnbr_fisico).mean()
    viol_pct = torch.relu(PCT_PISO_FISICO - pct_fisico).mean()
    return float(lambda_pinn) * (viol_dnbr + PESO_PINN_PCT * viol_pct)


def predecir(modelo: nn.Module, x: np.ndarray, lote: int = 2048) -> np.ndarray:
    """Devuelve predicciones normalizadas (N, 2) evaluadas por lotes sin gradientes."""
    modelo.eval()
    partes = []
    with torch.no_grad():
        for inicio in range(0, len(x), lote):
            xb = torch.from_numpy(np.ascontiguousarray(x[inicio : inicio + lote], dtype=np.float32))
            partes.append(modelo(xb).numpy())
    return np.concatenate(partes, axis=0) if partes else np.empty((0, 2), dtype=np.float32)


def entrenar(
    x_train: np.ndarray,
    y_train: np.ndarray,
    x_val: np.ndarray,
    y_val: np.ndarray,
    escalador_y: EscaladorTermico,
    modo_dnbr: str,
    hiperparametros: Dict,
    semilla: int,
    dispositivo: str = "cpu",
) -> ResultadoEntrenamiento:
    """Entrena FNN-SELU con Adam, penalización física PINN, early stopping y tiempo por época."""
    validar_modo_dnbr(modo_dnbr)
    fijar_semilla(semilla)
    hardware = detectar_hardware(dispositivo=dispositivo)

    xt = torch.from_numpy(np.ascontiguousarray(x_train, dtype=np.float32))
    yt = torch.from_numpy(np.ascontiguousarray(y_train, dtype=np.float32))
    xv = torch.from_numpy(np.ascontiguousarray(x_val, dtype=np.float32)).to(dispositivo)
    yv = torch.from_numpy(np.ascontiguousarray(y_val, dtype=np.float32)).to(dispositivo)

    media_y_t = torch.tensor(escalador_y.media, dtype=torch.float32, device=dispositivo)
    escala_y_t = torch.tensor(escalador_y.escala, dtype=torch.float32, device=dispositivo)

    modelo = FNNSELUTermica(
        entradas=x_train.shape[-1],
        capas_ocultas=hiperparametros.get("capas_ocultas", CAPAS_OCULTAS),
        salidas=2,
        dropout=float(hiperparametros.get("dropout", 0.0)),
    ).to(dispositivo)

    criterio = nn.MSELoss()
    optimizador = torch.optim.Adam(
        modelo.parameters(),
        lr=float(hiperparametros["lr"]),
        weight_decay=float(hiperparametros["weight_decay"]),
    )
    lote = int(hiperparametros["lote"])
    epocas = int(hiperparametros["epocas"])
    paciencia = int(hiperparametros["paciencia"])
    lambda_pinn = float(hiperparametros["lambda_pinn"])

    generador = torch.Generator().manual_seed(semilla)
    mejor_val_mse = float("inf")
    mejor_epoca = 0
    mejor_estado = copy.deepcopy(modelo.state_dict())
    sin_mejora = 0
    historial: List[Dict[str, float]] = []

    for epoca in range(1, epocas + 1):
        t0 = time.perf_counter()
        modelo.train()
        perm = torch.randperm(len(xt), generator=generador)
        suma_loss = 0.0
        suma_mse = 0.0
        suma_pinn = 0.0
        n_lotes = 0

        for inicio in range(0, len(xt), lote):
            idx = perm[inicio : inicio + lote]
            xb = xt[idx].to(dispositivo)
            yb = yt[idx].to(dispositivo)
            optimizador.zero_grad()
            pred = modelo(xb)
            mse = criterio(pred, yb)
            pinn = perdida_pinn(pred, media_y_t, escala_y_t, modo_dnbr, lambda_pinn)
            loss = mse + pinn
            loss.backward()
            nn.utils.clip_grad_norm_(modelo.parameters(), max_norm=5.0)
            optimizador.step()

            suma_loss += float(loss.item())
            suma_mse += float(mse.item())
            suma_pinn += float(pinn.item())
            n_lotes += 1

        modelo.eval()
        with torch.no_grad():
            pred_val = modelo(xv)
            val_mse = float(criterio(pred_val, yv).item())
            val_pinn = float(perdida_pinn(pred_val, media_y_t, escala_y_t, modo_dnbr, lambda_pinn).item())
            val_loss = val_mse + val_pinn

        duracion_s = time.perf_counter() - t0
        historial.append(
            {
                "epoca": epoca,
                "train_loss": round(suma_loss / max(1, n_lotes), 6),
                "train_mse": round(suma_mse / max(1, n_lotes), 6),
                "train_pinn": round(suma_pinn / max(1, n_lotes), 6),
                "val_loss": round(val_loss, 6),
                "val_mse": round(val_mse, 6),
                "val_pinn": round(val_pinn, 6),
                "duracion_s": round(duracion_s, 4),
            }
        )

        if val_mse < mejor_val_mse:
            mejor_val_mse = val_mse
            mejor_epoca = epoca
            mejor_estado = copy.deepcopy(modelo.state_dict())
            sin_mejora = 0
        else:
            sin_mejora += 1
            if sin_mejora >= paciencia:
                break

    modelo.load_state_dict(mejor_estado)
    modelo.eval()

    duraciones = [float(h["duracion_s"]) for h in historial]
    tiempos = {
        "epocas_ejecutadas": len(historial),
        "tiempo_total_s": round(sum(duraciones), 4),
        "tiempo_medio_epoca_s": round(float(np.mean(duraciones)), 4) if duraciones else 0.0,
        "tiempo_min_epoca_s": round(min(duraciones), 4) if duraciones else 0.0,
        "tiempo_max_epoca_s": round(max(duraciones), 4) if duraciones else 0.0,
    }
    return ResultadoEntrenamiento(
        modelo=modelo,
        historial=historial,
        mejor_epoca=mejor_epoca,
        mejor_val_mse=round(mejor_val_mse, 6),
        tiempos=tiempos,
        hardware=hardware,
    )
