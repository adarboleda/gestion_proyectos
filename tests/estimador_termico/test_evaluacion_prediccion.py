"""Pruebas unitarias para evaluación física e inferencia consultiva (T008)."""
import json

import numpy as np
import pytest
import torch

from estimador_termico.caracteristicas import ajustar_escalador, extraer_caracteristicas_causales
from estimador_termico.config import AVISO, CAPAS_OCULTAS
from estimador_termico.evaluacion import construir_reporte, evaluar_conjunto, formatear_reporte
from estimador_termico.modelo import FNNSELUTermica
from estimador_termico.prediccion import cargar
from preparacion_pwr3l.config import PASOS, VARIABLES_ENTRADA


def test_evaluar_conjunto_y_region_critica_y_formateo():
    real_a = np.array([[2.0, 300.0], [3.5, 350.0], [20.0, 450.0]], dtype=np.float32)
    pred_a = np.array([[2.2, 310.0], [3.3, 340.0], [18.0, 460.0]], dtype=np.float32)
    real_b = np.array([[1.8, 320.0], [8.0, 400.0]], dtype=np.float32)
    pred_b = np.array([[1.9, 325.0], [8.5, 395.0]], dtype=np.float32)

    met = evaluar_conjunto(
        {"R1": real_a, "R2": real_b},
        {"R1": pred_a, "R2": pred_b},
        {"R1": "LOCA", "R2": "NORM"},
    )
    assert met["dnbr"]["valores_negativos"] == 0
    assert met["pct"]["valores_negativos"] == 0
    assert met["dnbr"]["n_puntos_region_critica"] == 3  # reales: 2.0, 3.5, 1.8 (< 5.0)
    assert met["dnbr"]["mae_region_critica"] == pytest.approx((0.2 + 0.2 + 0.1) / 3.0, abs=1e-4)
    assert "LOCA" in met["por_clase"] and "NORM" in met["por_clase"]
    assert len(met["por_corrida"]) == 2

    reporte = construir_reporte(
        modo_dnbr="log",
        configuracion={
            "semilla": 42,
            "mejor_epoca": 2,
            "mejor_val_mse": 0.05,
            "hiperparametros": {"lambda_pinn": 0.1},
            "tiempos": {
                "epocas_ejecutadas": 5,
                "tiempo_total_s": 1.25,
                "tiempo_medio_epoca_s": 0.25,
                "tiempo_min_epoca_s": 0.20,
                "tiempo_max_epoca_s": 0.30,
            },
            "hardware": {
                "dispositivo": "cpu",
                "cpu_nombre": "x86_64",
                "nucleos_logicos": 8,
                "hilos_torch": 6,
                "so": "Windows 11",
                "python": "3.12",
                "torch": "2.15",
                "gpu": None,
            },
            "corridas": {"train": ["R0"], "val": ["R1"], "test": ["R2"]},
            "muestras": {"train": 100, "val": 3, "test": 2},
        },
        validacion=met,
        prueba=met,
    )
    assert reporte["aviso"] == AVISO
    texto = formatear_reporte(reporte)
    assert "ESTIMADOR TÉRMICO FNN-SELU" in texto
    assert "Hardware" in texto
    assert "tiempo_medio_epoca_s" in json.dumps(reporte)
    assert "DNBR < 5.0" in texto


def test_cargar_y_predecir_consultivo(tmp_path, sinteticas):
    c = sinteticas.corridas[0]
    serie_in = c.serie[:, : len(VARIABLES_ENTRADA)]
    feat = extraer_caracteristicas_causales(serie_in)
    esc_x = ajustar_escalador(feat)
    esc_y = ajustar_escalador(np.array([[np.log(2.5), 300.0], [np.log(50.0), 500.0]], dtype=np.float32))

    torch.manual_seed(42)
    modelo = FNNSELUTermica(entradas=130, capas_ocultas=CAPAS_OCULTAS, salidas=2, dropout=0.0)
    torch.save(modelo.state_dict(), tmp_path / "modelo.pt")
    cfg = {
        "aviso": AVISO,
        "modo_dnbr": "log",
        "variables_entrada": list(VARIABLES_ENTRADA),
        "dimension_caracteristicas": 130,
        "hiperparametros": {"capas_ocultas": list(CAPAS_OCULTAS), "dropout": 0.0},
        "escalador_x": {"media": esc_x.media.tolist(), "escala": esc_x.escala.tolist(), "filas_ajuste": PASOS},
        "escalador_y": {"media": esc_y.media.tolist(), "escala": esc_y.escala.tolist(), "filas_ajuste": 2},
    }
    (tmp_path / "modelo.json").write_text(json.dumps(cfg), encoding="utf-8")

    estimador = cargar(tmp_path)
    out = estimador.estimar(serie_in)
    assert out["dnbr"].shape == (PASOS,)
    assert out["pct"].shape == (PASOS,)
    assert np.all(out["dnbr"] > 0.0)
    assert out["modo_dnbr"] == "log"
    assert "consultiva" in out["aviso"].lower()

    with pytest.raises(ValueError):
        estimador.estimar(np.zeros((10, 5), dtype=np.float32))
