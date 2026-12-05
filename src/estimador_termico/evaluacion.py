"""Evaluación física de DNBR y PCT, verificación de no negatividad y reporte JSON/texto."""
from typing import Dict, List, Optional

import numpy as np

from estimador_termico.config import AVISO, DNBR_PISO_FISICO, DNBR_REGION_CRITICA


def _r2_seguro(y_real: np.ndarray, y_pred: np.ndarray) -> Optional[float]:
    if len(y_real) == 0:
        return None
    ss_tot = float(np.sum((y_real - np.mean(y_real)) ** 2))
    if ss_tot <= 1e-12:
        return None
    ss_res = float(np.sum((y_real - y_pred) ** 2))
    return round(1.0 - ss_res / ss_tot, 6)


def _metricas_dnbr(
    real_all: np.ndarray,
    pred_all: np.ndarray,
    dmin_err: List[float],
    region_critica: float = DNBR_REGION_CRITICA,
    piso_fisico: float = DNBR_PISO_FISICO,
) -> Dict[str, object]:
    err = pred_all - real_all
    crit = real_all < region_critica
    n_crit = int(np.sum(crit))
    negativos = int(np.sum(pred_all <= 0.0))
    viol_piso = int(np.sum(pred_all < piso_fisico))
    n = len(real_all)

    return {
        "n_puntos": n,
        "mae": round(float(np.mean(np.abs(err))), 6) if n else None,
        "rmse": round(float(np.sqrt(np.mean(err ** 2))), 6) if n else None,
        "r2": _r2_seguro(real_all, pred_all),
        "sesgo": round(float(np.mean(err)), 6) if n else None,
        "n_puntos_region_critica": n_crit,
        "mae_region_critica": round(float(np.mean(np.abs(err[crit]))), 6) if n_crit else None,
        "rmse_region_critica": round(float(np.sqrt(np.mean(err[crit] ** 2))), 6) if n_crit else None,
        "dnbr_minimo_error_medio": round(float(np.mean(dmin_err)), 6) if dmin_err else None,
        "dnbr_minimo_error_max": round(float(np.max(dmin_err)), 6) if dmin_err else None,
        "valores_negativos": negativos,
        "violaciones_piso_fisico": viol_piso,
        "tasa_violaciones_piso": round(float(viol_piso / n), 6) if n else 0.0,
    }


def _metricas_pct(
    real_all: np.ndarray,
    pred_all: np.ndarray,
    pmax_err: List[float],
) -> Dict[str, object]:
    err = pred_all - real_all
    n = len(real_all)
    negativos = int(np.sum(pred_all < 0.0))
    return {
        "n_puntos": n,
        "mae_C": round(float(np.mean(np.abs(err))), 6) if n else None,
        "rmse_C": round(float(np.sqrt(np.mean(err ** 2))), 6) if n else None,
        "r2": _r2_seguro(real_all, pred_all),
        "sesgo_C": round(float(np.mean(err)), 6) if n else None,
        "pct_maxima_error_medio_C": round(float(np.mean(pmax_err)), 6) if pmax_err else None,
        "pct_maxima_error_max_C": round(float(np.max(pmax_err)), 6) if pmax_err else None,
        "valores_negativos": negativos,
    }


def evaluar_conjunto(
    y_fisico_por_corrida: Dict[str, np.ndarray],
    y_pred_por_corrida: Dict[str, np.ndarray],
    clases_por_corrida: Dict[str, str],
) -> Dict[str, object]:
    """Evalúa métricas físicas globales, región DNBR < 5, por clase y por corrida."""
    ids = sorted(y_fisico_por_corrida.keys())
    if not ids:
        return {
            "corridas": 0,
            "dnbr": _metricas_dnbr(np.empty(0), np.empty(0), []),
            "pct": _metricas_pct(np.empty(0), np.empty(0), []),
            "por_clase": {},
            "por_corrida": [],
        }

    reales = []
    predichos = []
    dmin_errs = []
    pmax_errs = []
    por_corrida = []
    agrupado_clase: Dict[str, List[str]] = {}

    for rid in ids:
        yr = np.asarray(y_fisico_por_corrida[rid], dtype=np.float64)
        yp = np.asarray(y_pred_por_corrida[rid], dtype=np.float64)
        clase = clases_por_corrida[rid]
        agrupado_clase.setdefault(clase, []).append(rid)

        reales.append(yr)
        predichos.append(yp)

        err_dmin = float(abs(np.min(yp[:, 0]) - np.min(yr[:, 0])))
        err_pmax = float(abs(np.max(yp[:, 1]) - np.max(yr[:, 1])))
        dmin_errs.append(err_dmin)
        pmax_errs.append(err_pmax)

        crit = yr[:, 0] < DNBR_REGION_CRITICA
        por_corrida.append(
            {
                "corrida": rid,
                "clase": clase,
                "dnbr_mae": round(float(np.mean(np.abs(yp[:, 0] - yr[:, 0]))), 4),
                "dnbr_mae_critica": (
                    round(float(np.mean(np.abs(yp[crit, 0] - yr[crit, 0]))), 4)
                    if np.any(crit)
                    else None
                ),
                "dnbr_min_real": round(float(np.min(yr[:, 0])), 4),
                "dnbr_min_pred": round(float(np.min(yp[:, 0])), 4),
                "dnbr_negativos": int(np.sum(yp[:, 0] <= 0.0)),
                "pct_mae_C": round(float(np.mean(np.abs(yp[:, 1] - yr[:, 1]))), 4),
                "pct_max_real_C": round(float(np.max(yr[:, 1])), 4),
                "pct_max_pred_C": round(float(np.max(yp[:, 1])), 4),
            }
        )

    yr_all = np.vstack(reales)
    yp_all = np.vstack(predichos)

    por_clase = {}
    for clase, rids_clase in sorted(agrupado_clase.items()):
        yr_c = np.vstack([y_fisico_por_corrida[r] for r in rids_clase])
        yp_c = np.vstack([y_pred_por_corrida[r] for r in rids_clase])
        d_c = [float(abs(np.min(y_pred_por_corrida[r][:, 0]) - np.min(y_fisico_por_corrida[r][:, 0]))) for r in rids_clase]
        p_c = [float(abs(np.max(y_pred_por_corrida[r][:, 1]) - np.max(y_fisico_por_corrida[r][:, 1]))) for r in rids_clase]
        por_clase[clase] = {
            "corridas": len(rids_clase),
            "dnbr": _metricas_dnbr(yr_c[:, 0], yp_c[:, 0], d_c),
            "pct": _metricas_pct(yr_c[:, 1], yp_c[:, 1], p_c),
        }

    return {
        "corridas": len(ids),
        "dnbr": _metricas_dnbr(yr_all[:, 0], yp_all[:, 0], dmin_errs),
        "pct": _metricas_pct(yr_all[:, 1], yp_all[:, 1], pmax_errs),
        "por_clase": por_clase,
        "por_corrida": por_corrida,
    }


def construir_reporte(
    modo_dnbr: str,
    configuracion: Dict,
    validacion: Dict,
    prueba: Dict,
) -> Dict:
    """Consolida resultados de entrenamiento, hardware, tiempos, validación y prueba."""
    return {
        "aviso": AVISO,
        "modo_dnbr": modo_dnbr,
        "dnbr_region_critica": DNBR_REGION_CRITICA,
        "dnbr_piso_fisico": DNBR_PISO_FISICO,
        "entrenamiento": {
            "mejor_epoca": configuracion["mejor_epoca"],
            "mejor_val_mse": configuracion["mejor_val_mse"],
            "lambda_pinn": configuracion["hiperparametros"]["lambda_pinn"],
            "semilla": configuracion["semilla"],
        },
        "tiempos": configuracion["tiempos"],
        "hardware": configuracion["hardware"],
        "reparto": {
            conjunto: {
                "corridas": len(configuracion["corridas"][conjunto]),
                "muestras": configuracion["muestras"][conjunto],
            }
            for conjunto in ("train", "val", "test")
        },
        "validacion": validacion,
        "prueba": prueba,
    }


def _fmt(v: Optional[float], dec: int = 4) -> str:
    return "—" if v is None else f"{v:.{dec}f}"


def formatear_reporte(reporte: Dict) -> str:
    """Genera reporte legible con hardware, tiempos y métricas físicas."""
    hw = reporte.get("hardware", {})
    tm = reporte.get("tiempos", {})
    ent = reporte.get("entrenamiento", {})

    lineas = [
        "================================================================================",
        "             ESTIMADOR TÉRMICO FNN-SELU CON PENALIZACIÓN FÍSICA (PWR 3L)",
        "================================================================================",
        f"Aviso: {reporte['aviso']}",
        f"Modo DNBR: {reporte['modo_dnbr']} | Semilla: {ent.get('semilla')} | lambda_pinn: {ent.get('lambda_pinn')}",
        f"Mejor época: {ent.get('mejor_epoca')} (val_mse={_fmt(ent.get('mejor_val_mse'), 6)})",
        "",
        "== Hardware y Tiempos de Entrenamiento ==",
        f"  Dispositivo: {hw.get('dispositivo')} | CPU: {hw.get('cpu_nombre')} | Núcleos: {hw.get('nucleos_logicos')} | Hilos PyTorch: {hw.get('hilos_torch')}",
        f"  SO: {hw.get('so')} | Python: {hw.get('python')} | PyTorch: {hw.get('torch')} | GPU: {hw.get('gpu')}",
        f"  Épocas ejecutadas: {tm.get('epocas_ejecutadas')} | Tiempo total: {_fmt(tm.get('tiempo_total_s'), 3)} s",
        f"  Tiempo por época -> media: {_fmt(tm.get('tiempo_medio_epoca_s'), 3)} s | mín: {_fmt(tm.get('tiempo_min_epoca_s'), 3)} s | máx: {_fmt(tm.get('tiempo_max_epoca_s'), 3)} s",
        "",
    ]

    for titulo, clave in [("Validación (val)", "validacion"), ("Prueba (test)", "prueba")]:
        b = reporte.get(clave, {})
        d = b.get("dnbr", {})
        p = b.get("pct", {})
        lineas += [
            f"== Conjunto: {titulo} ({b.get('corridas', 0)} corridas) ==",
            f"  DNBR global -> MAE: {_fmt(d.get('mae'))} | RMSE: {_fmt(d.get('rmse'))} | R²: {_fmt(d.get('r2'))} | Negativos: {d.get('valores_negativos', 0)}",
            f"  DNBR < 5.0  -> puntos: {d.get('n_puntos_region_critica', 0)} | MAE: {_fmt(d.get('mae_region_critica'))} | RMSE: {_fmt(d.get('rmse_region_critica'))} | Error DNBR mín medio: {_fmt(d.get('dnbr_minimo_error_medio'))}",
            f"  DNBR < 1.0  -> violaciones piso físico: {d.get('violaciones_piso_fisico', 0)} (tasa {_fmt(d.get('tasa_violaciones_piso'))})",
            f"  PCT (°C)    -> MAE: {_fmt(p.get('mae_C'))} °C | RMSE: {_fmt(p.get('rmse_C'))} °C | R²: {_fmt(p.get('r2'))} | Error PCT máx medio: {_fmt(p.get('pct_maxima_error_medio_C'))} °C | Negativos: {p.get('valores_negativos', 0)}",
            "  Por clase:",
        ]
        for clase, cb in b.get("por_clase", {}).items():
            cd = cb.get("dnbr", {})
            cp = cb.get("pct", {})
            lineas.append(
                f"    - {clase:<8} ({cb.get('corridas', 0)} corridas): "
                f"DNBR MAE={_fmt(cd.get('mae'))}, DNBR<5 MAE={_fmt(cd.get('mae_region_critica'))}, "
                f"PCT MAE={_fmt(cp.get('mae_C'))} °C, Negativos={cd.get('valores_negativos', 0)}"
            )
        lineas.append("")

    lineas.append("================================================================================")
    return "\n".join(lineas) + "\n"
