"""Pruebas unitarias para arquitectura FNN-SELU, pérdida PINN, tiempos y hardware (T005)."""
import numpy as np
import pytest
import torch

from estimador_termico.caracteristicas import ajustar_escalador
from estimador_termico.config import CAPAS_OCULTAS
from estimador_termico.entrenamiento import (
    detectar_hardware,
    entrenar,
    perdida_pinn,
    predecir,
)
from estimador_termico.modelo import FNNSELUTermica


def test_arquitectura_fnn_selu_7_capas_e_inicializacion_lecun():
    modelo = FNNSELUTermica(entradas=130, capas_ocultas=CAPAS_OCULTAS, salidas=2, dropout=0.0)
    lineales = [m for m in modelo.modules() if isinstance(m, torch.nn.Linear)]
    selus = [m for m in modelo.modules() if isinstance(m, torch.nn.SELU)]
    assert len(lineales) == 7
    assert len(selus) == 6
    assert lineales[0].in_features == 130
    assert lineales[-1].out_features == 2

    # La inicialización LeCun normal debe tener sesgo en cero
    for capa in lineales:
        assert torch.allclose(capa.bias, torch.zeros_like(capa.bias))

    # Soporta batch 2D (B, 130) y 3D (N, T, 130)
    assert modelo(torch.zeros((8, 130))).shape == (8, 2)
    assert modelo(torch.zeros((2, 10, 130))).shape == (2, 10, 2)

    with pytest.raises(ValueError):
        FNNSELUTermica(entradas=130, capas_ocultas=[64, 64])


def test_perdida_pinn_penaliza_bajo_piso_fisico_en_ambos_modos():
    media = torch.tensor([1.0, 300.0], dtype=torch.float32)
    escala = torch.tensor([1.0, 100.0], dtype=torch.float32)

    # Modo acotado: pred_norm = [-2.0, -3.0] -> dnbr = -1.0 (< 1.0), pct = 0.0 (< 100.0)
    pred_viol = torch.tensor([[-2.0, -3.0]], dtype=torch.float32, requires_grad=True)
    loss_acotado = perdida_pinn(pred_viol, media, escala, modo_dnbr="acotado", lambda_pinn=0.1)
    assert loss_acotado.item() > 0.0
    loss_acotado.backward()
    assert pred_viol.grad is not None and pred_viol.grad.abs().sum().item() > 0.0

    # Sin violaciones físicas -> pérdida PINN debe ser 0
    pred_segura = torch.tensor([[1.0, 0.0]], dtype=torch.float32)
    assert perdida_pinn(pred_segura, media, escala, modo_dnbr="acotado", lambda_pinn=0.1).item() == 0.0

    # Modo log: dnbr_log = -1.5 -> exp(-1.5) ≈ 0.223 (< 1.0) debe penalizarse
    pred_log_bajo = torch.tensor([[-2.5, 0.0]], dtype=torch.float32, requires_grad=True)
    loss_log = perdida_pinn(pred_log_bajo, media, escala, modo_dnbr="log", lambda_pinn=0.1)
    assert loss_log.item() > 0.0
    loss_log.backward()
    assert pred_log_bajo.grad is not None

    # lambda_pinn = 0 devuelve exactamente 0
    assert perdida_pinn(pred_log_bajo.detach(), media, escala, modo_dnbr="log", lambda_pinn=0.0).item() == 0.0


def test_detectar_hardware_y_entrenamiento_determinista_con_tiempos():
    hw = detectar_hardware()
    for clave in ("dispositivo", "cpu_nombre", "nucleos_logicos", "hilos_torch", "so", "python", "torch", "gpu"):
        assert clave in hw

    rng = np.random.default_rng(123)
    x_tr = rng.standard_normal((200, 130)).astype(np.float32)
    y_tr = np.stack([x_tr[:, 0] * 0.5, x_tr[:, 1] * 0.3], axis=1).astype(np.float32)
    x_va = rng.standard_normal((60, 130)).astype(np.float32)
    y_va = np.stack([x_va[:, 0] * 0.5, x_va[:, 1] * 0.3], axis=1).astype(np.float32)

    esc_y = ajustar_escalador(np.array([[1.0, 300.0], [2.0, 350.0]], dtype=np.float32))
    hp = {
        "capas_ocultas": list(CAPAS_OCULTAS),
        "dropout": 0.0,
        "lr": 1e-3,
        "weight_decay": 1e-4,
        "lote": 64,
        "epocas": 4,
        "paciencia": 3,
        "lambda_pinn": 0.1,
    }

    res1 = entrenar(x_tr, y_tr, x_va, y_va, esc_y, modo_dnbr="log", hiperparametros=hp, semilla=42)
    res2 = entrenar(x_tr, y_tr, x_va, y_va, esc_y, modo_dnbr="log", hiperparametros=hp, semilla=42)

    assert len(res1.historial) >= 1
    for reg in res1.historial:
        assert "duracion_s" in reg and reg["duracion_s"] >= 0.0
        assert "val_mse" in reg and "val_pinn" in reg
    assert res1.tiempos["tiempo_total_s"] >= 0.0
    assert res1.tiempos["tiempo_medio_epoca_s"] >= 0.0
    assert res1.mejor_epoca == res2.mejor_epoca
    assert res1.mejor_val_mse == pytest.approx(res2.mejor_val_mse)

    p1 = predecir(res1.modelo, x_va)
    p2 = predecir(res2.modelo, x_va)
    np.testing.assert_allclose(p1, p2, atol=1e-7)
