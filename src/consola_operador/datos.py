"""Construcción sincronizada de datos de prueba para la consola del operador bilingüe (017)."""
from typing import Dict, List, Optional, Sequence

import numpy as np
import torch

from clasificador_etapa1.config import FAMILIAS, TAU_MIN_S
from clasificador_etapa1.muestras import ventanas
from clasificador_etapa2.config import INCIERTO as INCIERTO_E2, NO_APLICA
from consola_operador.config import (
    AVISO_EN,
    AVISO_ES,
    INSTANTE_NORM_S,
    INSTANTES_EVENTO_S,
    MAX_VARIABLES_CONTRAFACTICO,
    SEMILLA,
    SENALES_CONTEXTO,
)
from consola_operador.traducciones import (
    EOP_I18N,
    TEXTOS,
    catalogo_sensores_i18n,
    traducir_contrafactico_bilingue,
    traducir_frase_local_en,
)
from contrafacticos.motor import MotorContrafactico
from contrafacticos.perfiles import construir_perfiles
from estimador_termico.caracteristicas import INDICE_DNBR, INDICE_TPCT
from explicabilidad.catalogo import sensor as catalogo_sensor
from explicabilidad.evaluacion import instantes_prueba
from explicabilidad.explicador import explicar_etapa1
from explicabilidad.referencia import referencia_etapa1
from mapeo_eop.config import DNBR_LIMITE, PCT_LIMITE
from mapeo_eop.mapeo import alertas_termicas, procedimiento
from preparacion_pwr3l.config import PASOS, VARIABLES_ENTRADA
from preparacion_pwr3l.descubrimiento import Corrida

COL_IN = {v: i for i, v in enumerate(VARIABLES_ENTRADA)}


def _inferencia_etapa1_corrida(etapa1, serie: np.ndarray) -> tuple:
    n_pasos = len(serie)
    escalada = ((serie - etapa1.media) / etapa1.escala).astype(np.float32)
    taus = np.arange(TAU_MIN_S - 1, n_pasos, dtype=np.int64)
    x_win = ventanas(escalada, taus)

    etapa1.modelo.eval()
    with torch.no_grad():
        logits = etapa1.modelo(torch.from_numpy(x_win))
        probs_validas = torch.softmax(logits, dim=1).numpy()

    recs = ["INCIERTO"] * n_pasos
    probs_por_fam = {f: [round(1.0 / len(etapa1.familias), 4)] * n_pasos for f in etapa1.familias}

    for idx_t, t in enumerate(taus):
        p = probs_validas[idx_t]
        for j, fam in enumerate(etapa1.familias):
            probs_por_fam[fam][int(t)] = round(float(p[j]), 4)
        mejor = int(np.argmax(p))
        recs[int(t)] = str(etapa1.familias[mejor]) if float(p[mejor]) >= float(etapa1.umbral) else "INCIERTO"

    return recs, probs_por_fam


def _inferencia_etapa2_corrida(etapa2, canales: Optional[np.ndarray], recs_e1: Sequence[str]) -> Dict[str, object]:
    n_pasos = len(recs_e1)
    recs = [NO_APLICA] * n_pasos
    probs_dict = {"LOCA": [0.0] * n_pasos, "LOCAC": [0.0] * n_pasos}
    if etapa2 is None or canales is None:
        return {"recomendacion": recs, "probabilidades": probs_dict}

    indices_loca = [t for t, r in enumerate(recs_e1) if r == "LOCA" and t >= TAU_MIN_S - 1]
    if not indices_loca:
        return {"recomendacion": recs, "probabilidades": probs_dict}

    escalada = ((canales - etapa2.media) / etapa2.escala).astype(np.float32)
    taus = np.array(indices_loca, dtype=np.int64)
    x_win = ventanas(escalada, taus)
    etapa2.modelo.eval()
    with torch.no_grad():
        logits = etapa2.modelo(torch.from_numpy(x_win))
        probs_v = torch.softmax(logits, dim=1).numpy()

    for idx_k, t in enumerate(taus):
        p = probs_v[idx_k]
        for j, cl in enumerate(etapa2.clases):
            probs_dict[cl][int(t)] = round(float(p[j]), 4)
        mejor = int(np.argmax(p))
        recs[int(t)] = str(etapa2.clases[mejor]) if float(p[mejor]) >= float(etapa2.umbral) else INCIERTO_E2

    return {"recomendacion": recs, "probabilidades": probs_dict}


def _formatear_local_bilingue(exp_e1: Dict) -> Dict:
    explicaciones = exp_e1.get("explicaciones", [])
    principal = explicaciones[0] if explicaciones else {}
    sensores_out = []
    for item in principal.get("principales", []):
        var = item["sensor"]
        cat = catalogo_sensor(var)
        sensores_out.append(
            {
                "sensor": var,
                "aporte": round(float(item["aporte"]), 4),
                "unidad": item.get("unidad", cat.unidad),
                "valor_inicial": round(float(item["valor_inicial"]), 2),
                "valor_final": round(float(item["valor_final"]), 2),
                "frase_es": item["frase"],
                "frase_en": traducir_frase_local_en(
                    variable=var,
                    aporte=float(item["aporte"]),
                    clase=principal.get("clase_explicada", exp_e1.get("diagnostico", "")),
                    valor_inicial=float(item["valor_inicial"]),
                    valor_final=float(item["valor_final"]),
                    unidad=item.get("unidad", cat.unidad),
                    decimales=cat.decimales,
                ),
            }
        )
    return {
        "metodo": principal.get("metodo", "oclusion"),
        "motivo_metodo": principal.get("motivo_metodo", ""),
        "diagnostico": exp_e1.get("diagnostico", "INCIERTO"),
        "firme": bool(exp_e1.get("firme", False)),
        "clase_explicada": principal.get("clase_explicada", "INCIERTO"),
        "sensores": sensores_out,
        "resumen_es": principal.get("frase_resumen", ""),
    }


def construir_datos_consola(
    corridas: Sequence[Corrida],
    inicios: Dict[str, Optional[float]],
    etapa1,
    estimador,
    etapa2=None,
    canales_etapa2: Optional[Dict[str, np.ndarray]] = None,
    regla_atws: Optional[Dict[str, Dict]] = None,
    origen_datos=None,
    usar_shap: bool = False,
    max_variables_cf: int = MAX_VARIABLES_CONTRAFACTICO,
    semilla: int = SEMILLA,
) -> Dict:
    """Construye la estructura completa de consola sobre prueba, validando cero fuga."""
    referencia = referencia_etapa1(corridas, etapa1.configuracion)
    perfiles_cf = construir_perfiles(corridas, etapa1.configuracion, inicios=inicios)
    motor_cf = MotorContrafactico(etapa1, perfiles_cf, max_variables=max_variables_cf)

    por_id = {c.id: c for c in corridas}
    ids_test = sorted(etapa1.configuracion["corridas"]["test"])
    corridas_test = [por_id[rid] for rid in ids_test if rid in por_id]

    n_in = len(VARIABLES_ENTRADA)
    casos: List[Dict] = []
    metodo_local_reportado = "shap" if usar_shap else "oclusion"

    for corrida in corridas_test:
        serie_in = np.asarray(corrida.serie[:, :n_in], dtype=np.float64)
        n_pasos = len(serie_in)
        tiempo = list(range(n_pasos))

        recs_e1, probs_e1 = _inferencia_etapa1_corrida(etapa1, serie_in)
        canales = canales_etapa2.get(corrida.id) if canales_etapa2 else None
        res_e2 = _inferencia_etapa2_corrida(etapa2, canales, recs_e1)

        info_regla = (regla_atws or {}).get(corrida.id)
        if info_regla is not None:
            atws = bool(info_regla.get("posible_atws", False))
            t_disparo = info_regla.get("t_demanda")
        else:
            atws = corrida.clase == "ATWS"
            t_disparo = inicios.get(corrida.id)

        procs_t: List[List[str]] = []
        for t in tiempo:
            fam = recs_e1[t]
            if fam in ("NORM", "INCIERTO"):
                procs_t.append([fam])
            else:
                atws_vigente = bool(atws and (t_disparo is None or t >= float(t_disparo)))
                p_list = procedimiento(fam, atws=atws_vigente)["procedimientos"]
                procs_t.append(p_list if p_list else [fam])

        est_term = estimador.estimar(serie_in)
        dnbr_est = np.asarray(est_term["dnbr"], dtype=np.float64)
        pct_est = np.asarray(est_term["pct"], dtype=np.float64)
        dnbr_real = np.asarray(corrida.serie[:, INDICE_DNBR], dtype=np.float64)
        pct_real = np.asarray(corrida.serie[:, INDICE_TPCT], dtype=np.float64)

        alertas_res = alertas_termicas(dnbr_est, pct_est, np.asarray(tiempo, dtype=np.float64), t_disparo)
        alertas = [
            {"tipo": a["tipo"], "t_s": float(a["t_s"]), "valor": round(float(a["valor"]), 3)}
            for a in alertas_res["alertas"]
        ]

        senales = {
            s: [round(float(v), 2) for v in serie_in[:, COL_IN[s]]]
            for s in SENALES_CONTEXTO
        }

        pares_inst = instantes_prueba([corrida], inicios, INSTANTES_EVENTO_S, INSTANTE_NORM_S, PASOS)
        explicaciones = []
        for _, inst in pares_inst:
            exp_e1 = explicar_etapa1(
                etapa1,
                serie_in,
                referencia,
                instante=int(inst),
                metodo=("automatico" if usar_shap else "oclusion"),
                semilla=semilla,
            )
            local_b = _formatear_local_bilingue(exp_e1)
            if local_b["metodo"] != "shap" and usar_shap:
                metodo_local_reportado = local_b["metodo"]

            atws_inst = bool(atws and (t_disparo is None or int(inst) >= float(t_disparo)))
            cf_raw = motor_cf.explicar(serie_in, instante=int(inst), atws=atws_inst)
            cf_frases = traducir_contrafactico_bilingue(cf_raw)
            explicaciones.append(
                {
                    "instante_s": int(inst),
                    "local": local_b,
                    "contrafactico": {
                        "encontrado": bool(cf_raw["encontrado"]),
                        "tipo_cambio": cf_raw["tipo_cambio"],
                        "num_variables": int(cf_raw["num_variables"]),
                        "variables": list(cf_raw["variables"]),
                        "alpha": cf_raw["alpha_necesario"],
                        "procedimiento_original": list(cf_raw["procedimiento_original"]),
                        "procedimiento_contrafactual": cf_raw["procedimiento_contrafactual"],
                        "frase_es": cf_frases["frase_es"],
                        "frase_en": cf_frases["frase_en"],
                    },
                }
            )

        fam_real = "LOCA" if corrida.clase in ("LOCA", "LOCAC") else ("TRANS" if corrida.clase in ("ATWS", "TRIP_OK") else "NORM")
        casos.append(
            {
                "id": corrida.id,
                "clase_real": corrida.clase,
                "familia_real": fam_real,
                "area_cm2": corrida.area,
                "t_inicio": inicios.get(corrida.id),
                "t_disparo": float(t_disparo) if t_disparo is not None else None,
                "atws": bool(atws),
                "tiempo": tiempo,
                "etapa1": {"recomendacion": recs_e1, "probabilidades": probs_e1},
                "etapa2": res_e2,
                "procedimiento": procs_t,
                "alertas": alertas,
                "dnbr": {
                    "estimado": [round(float(v), 3) for v in dnbr_est],
                    "real": [round(float(v), 3) for v in dnbr_real],
                },
                "pct": {
                    "estimado": [round(float(v), 2) for v in pct_est],
                    "real": [round(float(v), 2) for v in pct_real],
                },
                "senales": senales,
                "explicaciones": explicaciones,
            }
        )

    return {
        "aviso": {"es": AVISO_ES, "en": AVISO_EN},
        "meta": {
            "umbral_confianza": float(etapa1.umbral),
            "dnbr_limite_alerta": DNBR_LIMITE,
            "pct_limite_alerta": PCT_LIMITE,
            "instantes_evento_s": list(INSTANTES_EVENTO_S),
            "instante_norm_s": INSTANTE_NORM_S,
            "total_corridas": len(casos),
            "etapa2_disponible": bool(etapa2 is not None and canales_etapa2),
            "metodo_explicabilidad": metodo_local_reportado,
            "familias": list(FAMILIAS),
        },
        "i18n": {
            "es": dict(TEXTOS["es"]),
            "en": dict(TEXTOS["en"]),
            "eop": EOP_I18N,
            "sensores": catalogo_sensores_i18n(),
        },
        "corridas": casos,
    }
