"""Serialización de los ocho archivos publicados y del reporte de texto (016, contracts/salidas.md).

Los decimales llevan siempre 6 cifras y el orden de las filas es determinista (corrida, segundo, rango); el único
archivo que depende de la máquina es `tiempos.csv`.
"""
import csv
import io
import json
from collections import defaultdict
from importlib import metadata
from typing import Dict, List, Optional

import numpy as np

from evaluacion_fase4.componentes import Componentes
from evaluacion_fase4.config import (
    AVISO,
    AVISO_LIMITE,
    COLUMNAS_LINEA,
    DECIMALES,
    INSTANTE_NORM_S,
    INSTANTES_S,
    TAU_MIN_S,
)
from mapeo_eop.config import DNBR_LIMITE, PCT_LIMITE
from preparacion_pwr3l.descubrimiento import clave_id

COLUMNAS_EXPLICACIONES = (
    "corrida", "clase_real", "instante_s", "etapa", "diagnostico", "firme", "clase_explicada", "metodo",
    "motivo_metodo", "rango", "sensor", "aporte", "frase", "aviso",
)
COLUMNAS_FAMILIAS = (
    "familia_real", "fase", "corridas", "segundos", "correcto", "abstencion", "error_confianza_alta",
    "proc_coincide", "proc_ninguno", "proc_distinto", "sin_diagnostico",
)
COLUMNAS_ALERTAS = (
    "corrida", "clase_real", "tipo", "t_demanda", "segundos_alerta_est", "segundos_alerta_real", "aciertos",
    "falsas_alarmas", "omisiones", "primera_est_s", "primera_real_s", "alertas_antes_demanda",
)
COLUMNAS_TIEMPOS = ("etapa", "componente", "n", "mediana_s", "p95_s")


def _celda(valor) -> str:
    if valor is None:
        return ""
    if isinstance(valor, (bool, np.bool_)):
        return str(bool(valor))
    if isinstance(valor, (float, np.floating)):
        return f"{float(valor):.{DECIMALES}f}"
    return str(valor)


def _csv(columnas, filas) -> str:
    salida = io.StringIO()
    escritor = csv.writer(salida, lineterminator="\n")
    escritor.writerow(columnas)
    for fila in filas:
        escritor.writerow([_celda(fila.get(c)) for c in columnas])
    return salida.getvalue()


def _redondear(valor):
    if isinstance(valor, (bool, np.bool_)):
        return bool(valor)
    if isinstance(valor, (float, np.floating)):
        return round(float(valor), DECIMALES)
    if isinstance(valor, (int, np.integer)):
        return int(valor)
    if isinstance(valor, dict):
        return {k: _redondear(v) for k, v in valor.items()}
    if isinstance(valor, (list, tuple)):
        return [_redondear(v) for v in valor]
    return valor


def _json(contenido) -> str:
    return json.dumps(_redondear(contenido), ensure_ascii=False, indent=2) + "\n"


def _version_shap() -> Optional[str]:
    try:
        return metadata.version("shap")
    except metadata.PackageNotFoundError:
        return None


# --- Cada archivo ---------------------------------------------------------------------------------

def _linea_csv(filas: List[Dict]) -> str:
    return _csv(COLUMNAS_LINEA, sorted(filas, key=lambda f: (clave_id(f["corrida"]), f["segundo"])))


def _registros_ordenados(explicaciones: Dict) -> List[Dict]:
    return sorted(explicaciones["registros"], key=lambda r: (
        clave_id(r["corrida"]), r["instante_s"], r["etapa"], r["clase_explicada"]))


def _explicaciones_csv(explicaciones: Dict) -> str:
    filas = []
    for r in _registros_ordenados(explicaciones):
        base = {k: r[k] for k in ("corrida", "clase_real", "instante_s", "etapa", "diagnostico", "firme",
                                  "clase_explicada", "metodo", "motivo_metodo")}
        sensores = r["principales"] if not r["sin_destacado"] else []
        if sensores:
            for rango, p in enumerate(sensores, start=1):
                filas.append(dict(base, rango=rango, sensor=p["sensor"], aporte=p["aporte"], frase=p["frase"],
                                  aviso=AVISO if rango == 1 else ""))
        else:
            filas.append(dict(base, rango=0, sensor="", aporte=None, frase=r["frase_resumen"], aviso=AVISO))
    return _csv(COLUMNAS_EXPLICACIONES, filas)


def _explicaciones_json(explicaciones: Dict) -> str:
    return _json({
        "aviso": AVISO, "aviso_limite": AVISO_LIMITE, "shap_disponible": explicaciones["usar_shap"],
        "por_metodo": explicaciones["por_metodo"], "esperados": explicaciones["esperados"],
        "omitidos": explicaciones["omitidos"], "explicaciones": _registros_ordenados(explicaciones),
    })


def _configuracion(c: Componentes, explicaciones: Dict) -> Dict:
    return {
        "semilla": c.semilla, "shap": _version_shap(), "shap_disponible": explicaciones["usar_shap"],
        "umbral": c.clasificador1.umbral, "tau_min_s": TAU_MIN_S, "instantes_s": list(INSTANTES_S),
        "instante_norm_s": INSTANTE_NORM_S,
        "limites_termicos": {"dnbr_menor_que": DNBR_LIMITE, "pct_mayor_que_c": PCT_LIMITE,
                             "estado": "propuestos, sin validar con la experta"},
        "regla_atws": {"umbral_pwnt_pct": c.regla.umbral, "espera_s": c.regla.espera,
                       "retardos_s": c.regla.retardos, "retardo_por_defecto_s": c.regla.retardo_por_defecto},
        "corridas_prueba": [x.id for x in c.pruebas],
    }


def _tiempos_csv(c: Componentes) -> str:
    grupos = defaultdict(list)
    for t in c.tiempos:
        grupos[(t["etapa"], t["componente"])].append(t["segundos"])
    filas = [{"etapa": etapa, "componente": componente, "n": len(v), "mediana_s": float(np.median(v)),
              "p95_s": float(np.percentile(v, 95))} for (etapa, componente), v in sorted(grupos.items())]
    return _csv(COLUMNAS_TIEMPOS, filas)


# --- Reporte de texto -----------------------------------------------------------------------------

def _fila(valores, anchos) -> str:
    return "".join(f"{str(v):>{a}s}" if i else f"{str(v):<{a}s}" for i, (v, a) in enumerate(zip(valores, anchos)))


def _numero(valor) -> str:
    return "-" if valor is None else (f"{valor:g}" if isinstance(valor, (int, float)) else str(valor))


def _texto_metas(resumen: Dict) -> List[str]:
    lineas = []
    for meta in resumen["metas"].values():
        estado = {True: "cumple", False: "no cumple"}.get(meta["cumple"], "sin datos")
        lineas.append(f"- {meta['nombre']}: {meta['valor']} → {estado} (origen {meta['origen']})")
        lineas.append(f"    Definición: {meta['definicion']}")
        if "coincide_con_008" in meta:
            lineas.append(f"    Coincide con las funciones de 008 sobre las mismas probabilidades: "
                          f"{'sí' if meta['coincide_con_008'] else 'NO'}")
        if meta.get("corridas_con_error"):
            lineas.append(f"    Corridas con error de confianza alta: {', '.join(meta['corridas_con_error'])}")
        if meta.get("inciertas_no_evaluadas"):
            lineas.append(f"    Corridas con falla incierta, no evaluadas: {', '.join(meta['inciertas_no_evaluadas'])}")
        rama = meta.get("rama_equivocada")
        if rama:
            lineas.append(f"    Rama de la Etapa 2 equivocada con p ≥ 0,80: {rama['numerador']} de {rama['denominador']} "
                          f"corridas LOCA o LOCAC ({', '.join(rama['corridas']) or 'ninguna'})")
    return lineas


def _reporte(c: Componentes, resumen: Dict, explicaciones: Dict) -> str:
    anchos = (14, 14, 10, 10, 10, 10, 12, 10, 13)
    lineas = [
        "Evaluación integrada de la Fase 4 (funcionalidad 016) — PWR 3L", "",
        AVISO, AVISO_LIMITE, "",
        f"Corridas de prueba: {resumen['corridas']} ({', '.join(x.id for x in c.pruebas)}); semilla {c.semilla}.",
        resumen["orientativo"], "",
        "1. Qué recomienda el asistente frente a la clase real (segundos con diagnóstico, τ ≥ 5)",
        "   Correcto = familia diagnosticada (p ≥ 0,80) igual a la real; abstención = INCIERTO; error = otra familia con "
        "p ≥ 0,80.",
        "   Procedimiento: coincide con el esperado para la clase real, ninguno (no se recomendó o INCIERTO) o distinto "
        "(incluye falsas alarmas).",
        "   " + _fila(("Familia real", "Fase", "Corridas", "Segundos", "Correcto", "Abstenc.", "Error alta", "Proc. ok",
                       "Proc. ning."), anchos) + "  Proc. dist.  Sin diag.",
    ]
    for g in resumen["indicadores"]:
        lineas.append("   " + _fila((g["familia_real"], g["fase"], g["corridas"], g["segundos"], g["correcto"],
                                    g["abstencion"], g["error_confianza_alta"], g["proc_coincide"], g["proc_ninguno"]),
                                   anchos) + f"  {g['proc_distinto']:>10d}  {g['sin_diagnostico']:>8d}")
    sin_referencia = resumen["sin_referencia"]
    if sin_referencia["corridas"]:
        lineas.append(f"   Corridas con falla incierta, aparte: {', '.join(sin_referencia['corridas'])} "
                      f"({sin_referencia['segundos']} segundos con diagnóstico).")
    lineas += ["", "2. Metas heredadas de 008 y 009 (medidas sobre la recomendación integrada, conjunto de prueba)"]
    lineas += _texto_metas(resumen)
    regla = resumen["regla_atws"]
    lineas += [
        "", "3. Regla de ATWS (calibrada solo con entrenamiento; el asistente no modifica su decisión)",
        f"   ATWS reconocidos: {regla['reconocidos']} de {regla['atws_prueba']}; falsas alarmas: "
        f"{regla['falsas_alarmas']} de {regla['no_atws_prueba']} corridas que no son ATWS "
        f"({', '.join(regla['corridas_falsa_alarma']) or 'ninguna'}).",
        f"   Conflicto regla–Etapa 1 (la regla dice posible ATWS y la Etapa 1 no diagnostica TRANS): "
        f"{regla['conflicto_segundos']} segundos ({', '.join(regla['corridas_con_conflicto']) or 'ninguna corrida'}).",
    ]
    e2 = resumen["etapa2"]
    lineas += [
        "", "4. Etapa 2 en cascada (solo corridas LOCA y LOCAC, segundos posteriores a la falla)",
        f"   Segundos: {e2['segundos_loca_desde_falla']}; rama correcta: {e2['rama_correcta']}; rama equivocada: "
        f"{e2['rama_equivocada']}; UNCERTAIN: {e2['uncertain']}; no se ejecutó (la Etapa 1 no diagnosticó LOCA): "
        f"{e2['no_corrio']}.",
    ]
    a = resumen["alertas_resumen"]
    lineas += [
        "", f"5. Alertas térmicas frente a las curvas reales del simulador (DNBR < {DNBR_LIMITE:g} y PCT > "
            f"{PCT_LIMITE:g} °C, límites propuestos y sin validar)",
        f"   Corridas con demanda de disparo: {a['con_demanda']} de {a['corridas']}; con alerta estimada: "
        f"{a['con_alerta_est']}; con alerta real: {a['con_alerta_real']}.",
        f"   Segundos de alerta: aciertos {a['aciertos']}, falsas alarmas {a['falsas_alarmas']}, omisiones "
        f"{a['omisiones']}; alertas en NORM: {a['alertas_en_norm']}; alertas antes de la demanda: "
        f"{a['alertas_antes_demanda']}.",
    ]
    con_alertas = [x for x in resumen["alertas"] if x["segundos_alerta_est"] or x["segundos_alerta_real"]]
    if con_alertas:
        lineas.append("   " + _fila(("Corrida", "Tipo", "Acierto", "Falsa al.", "Omisión", "1ª est.", "1ª real"),
                                    (11, 7, 10, 10, 10, 10, 10)))
    else:
        lineas.append(f"   Ninguna corrida de prueba tiene alertas, ni estimadas ni reales (desde la demanda: DNBR real "
                      f"mínimo {_numero(a['dnbr_real_min_desde_demanda'])}, DNBR estimado mínimo "
                      f"{_numero(a['dnbr_est_min_desde_demanda'])}; PCT real máximo {_numero(a['pct_real_max_desde_demanda'])} °C, "
                      f"PCT estimado máximo {_numero(a['pct_est_max_desde_demanda'])} °C).")
    for x in con_alertas:
        lineas.append("   " + _fila((x["corrida"], x["tipo"], x["aciertos"], x["falsas_alarmas"], x["omisiones"],
                                    _numero(x["primera_est_s"]), _numero(x["primera_real_s"])), (11, 7, 10, 10, 10, 10, 10)))
    ex = resumen["explicaciones"]
    lineas += [
        "", "6. Explicaciones en los instantes fijos de 015 (+10 s y +30 s del inicio del evento; t = 60 s en NORM)",
        f"   Con SHAP: {ex['shap']}; por oclusión (respaldo): {ex['oclusion']}; instantes fuera de las 300 filas: "
        f"{ex['omitidos']} de {ex['esperados']} esperados.",
    ]
    if not ex["shap_disponible"] or not ex["shap"]:
        lineas.append("   SHAP no se usó: todas las explicaciones son por oclusión y no hay contraste entre métodos.")
    lineas += ["", "7. Resultado por corrida (segundos; «-» si no aplica)",
               "   " + _fila(("Corrida", "Clase", "Falla", "Demanda", "Decisión", "Diag. s", "ATWS s", "1ª corr.", "Err.30s"), anchos)]
    for r in resumen["por_corrida"]:
        lineas.append("   " + _fila((r["corrida"], r["clase_real"], _numero(r["t_falla"]), _numero(r["t_demanda"]),
                                    _numero(r["t_decision_atws"]), _numero(r["tiempo_diagnostico_s"]),
                                    _numero(r["tiempo_atws_desde_demanda_s"]),
                                    _numero(r["primera_recomendacion_correcta_s"]),
                                    _numero(r["errores_confianza_alta_30s"])), anchos))
    lineas += ["", "8. Limitaciones"]
    for x in resumen["limitaciones"]:
        marca = "causa verificada" if x["causa_verificada"] else "causa NO verificada"
        lineas.append(f"   - {x['texto']} [{x['alcance']}; {marca}]")
    lineas += ["", AVISO, AVISO_LIMITE]
    return "\n".join(lineas) + "\n"


# --- Publicación ----------------------------------------------------------------------------------

def construir_artefactos(c: Componentes, filas: List[Dict], explicaciones: Dict, resumen: Dict) -> Dict[str, str]:
    """Los ocho archivos del contrato como texto (nombre → contenido); no escribe nada."""
    resumen_json = dict(resumen, configuracion=_configuracion(c, explicaciones))
    resumen_json = {"configuracion": resumen_json.pop("configuracion"), **resumen_json}
    archivos = {
        "linea_tiempo.csv": _linea_csv(filas),
        "explicaciones.csv": _explicaciones_csv(explicaciones),
        "explicaciones.json": _explicaciones_json(explicaciones),
        "resumen_familias.csv": _csv(COLUMNAS_FAMILIAS, resumen["indicadores"]),
        "alertas.csv": _csv(COLUMNAS_ALERTAS, resumen["alertas"]),
        "resumen.json": _json(resumen_json),
        "reporte.txt": _reporte(c, resumen, explicaciones),
        "tiempos.csv": _tiempos_csv(c),
    }
    return archivos
