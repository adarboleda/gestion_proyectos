"""Evaluación contrafáctica sobre las corridas de prueba y comparación k <= 2 vs k > 2 (016)."""
from typing import Dict, Optional, Sequence

import numpy as np

from contrafacticos.config import AVISO, INSTANTE_NORM_S, INSTANTES_EVENTO_S
from contrafacticos.motor import MotorContrafactico
from explicabilidad.evaluacion import instantes_prueba
from preparacion_pwr3l.config import PASOS, VARIABLES_ENTRADA
from preparacion_pwr3l.descubrimiento import Corrida


def _estadisticos_latencia(tiempos_ms: Sequence[float]) -> Dict[str, float]:
    if not tiempos_ms:
        return {"mediana": 0.0, "p95": 0.0, "maxima": 0.0}
    arr = np.asarray(tiempos_ms, dtype=np.float64)
    return {
        "mediana": round(float(np.percentile(arr, 50)), 3),
        "p95": round(float(np.percentile(arr, 95)), 3),
        "maxima": round(float(np.max(arr)), 3),
    }


def evaluar_prueba(
    corridas_prueba: Sequence[Corrida],
    inicios: Dict[str, Optional[float]],
    motor: MotorContrafactico,
    atws_por_corrida: Optional[Dict[str, bool]] = None,
    instantes_evento_s: Sequence[int] = INSTANTES_EVENTO_S,
    instante_norm_s: int = INSTANTE_NORM_S,
) -> Dict[str, object]:
    """Evalúa explicaciones contrafácticas en instantes fijos de prueba y mide ganancia para k > 2."""
    atws_mapa = atws_por_corrida or {}
    pares = instantes_prueba(
        corridas_prueba,
        inicios,
        instantes=instantes_evento_s,
        instante_norm=instante_norm_s,
        filas=PASOS,
    )
    motor_k2 = (
        MotorContrafactico(
            motor.clasificador,
            motor.perfiles,
            max_variables=min(2, motor.max_variables),
            alpha_step=motor.alpha_step,
            top_candidatas_combo=motor.top_candidatas_combo,
        )
        if motor.max_variables > 2
        else motor
    )

    resultados = []
    resueltos_por_k: Dict[str, int] = {}
    tiempos_ms = []
    n_encontrados = 0
    n_cambio_proc = 0
    n_abstencion = 0
    n_no_encontrado = 0
    n_resueltos_k2 = 0
    n_cambio_proc_k2 = 0
    n_solo_mas_de_2 = 0

    for corrida, instante in pares:
        serie = np.asarray(corrida.serie[:, : len(VARIABLES_ENTRADA)], dtype=np.float64)
        atws = bool(atws_mapa.get(corrida.id, False))
        res = motor.explicar(serie, instante=instante, atws=atws)
        tiempos_ms.append(float(res["tiempo_ms"]))

        if res["encontrado"]:
            n_encontrados += 1
            k_str = str(res["num_variables"])
            resueltos_por_k[k_str] = resueltos_por_k.get(k_str, 0) + 1
            if res["tipo_cambio"] == "cambio_procedimiento":
                n_cambio_proc += 1
                if res["num_variables"] <= 2:
                    n_cambio_proc_k2 += 1
            elif res["tipo_cambio"] == "abstencion":
                n_abstencion += 1

            if res["num_variables"] <= 2:
                resuelto_k2 = True
                n_resueltos_k2 += 1
            else:
                # Comprobar qué habría logrado el límite k <= 2 en este instante
                r2 = motor_k2.explicar(serie, instante=instante, atws=atws)
                resuelto_k2 = bool(r2["encontrado"])
                if resuelto_k2:
                    n_resueltos_k2 += 1
                else:
                    n_solo_mas_de_2 += 1
        else:
            n_no_encontrado += 1
            resuelto_k2 = False

        resultados.append(
            {
                "corrida": corrida.id,
                "clase_real": corrida.clase,
                "instante_s": int(instante),
                "resuelto_hasta_k2": resuelto_k2,
                **res,
            }
        )

    total = len(resultados)
    cob_k2 = round(n_resueltos_k2 / total, 6) if total else 0.0
    cob_total = round(n_encontrados / total, 6) if total else 0.0
    resueltos_k_ord = {str(k): resueltos_por_k[str(k)] for k in sorted(map(int, resueltos_por_k))}

    return {
        "aviso": AVISO,
        "resumen_prueba": {
            "total_instantes": total,
            "encontrados_total": n_encontrados,
            "encontrados_cambio_procedimiento": n_cambio_proc,
            "encontrados_abstencion": n_abstencion,
            "no_encontrados": n_no_encontrado,
            "cobertura_total": cob_total,
            "cobertura_hasta_2_variables": cob_k2,
            "cobertura_con_mas_de_2_variables": cob_total,
            "ganancia_mas_de_2_variables": round(cob_total - cob_k2, 6),
            "cambios_procedimiento_hasta_k2": n_cambio_proc_k2,
            "cambios_procedimiento_con_mas_de_2": n_cambio_proc,
            "resueltos_solo_mas_de_2": n_solo_mas_de_2,
            "resueltos_por_k": resueltos_k_ord,
            "latencia_ms": _estadisticos_latencia(tiempos_ms),
        },
        "resultados": resultados,
    }
