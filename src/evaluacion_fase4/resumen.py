"""Resumen de resultados frente a la clase real, metas heredadas y contraste de alertas (016).

Todo se calcula sobre las filas de la línea de tiempo y la decisión de la regla de ATWS, sin cambiarlas. Los
indicadores se dan por grupo (familia real de la corrida × antes o desde la falla) con su definición y
denominador; los resultados desfavorables se publican con el mismo detalle que los favorables.
"""
from collections import defaultdict
from typing import Dict, List, Optional

from clasificador_etapa1.config import FAMILIA_DE_CLASE
from evaluacion_fase4.componentes import Componentes
from evaluacion_fase4.config import (
    ANTES_FALLA,
    AVISO,
    AVISO_LIMITE,
    COINCIDE,
    DESDE_FALLA,
    DISTINTO,
    INCIERTO,
    META_ATWS_S,
    META_DIAGNOSTICO_S,
    NINGUN_PROCEDIMIENTO,
    NINGUNO,
    POSIBLE_ATWS,
    PRIMEROS_S,
    SIN_DIAGNOSTICO,
    SIN_FALLA,
    SIN_REFERENCIA,
    TAU_MIN_S,
)
from evaluacion_fase4.linea_tiempo import lineas_de_filas
from mapeo_eop.config import DNBR_LIMITE, PCT_LIMITE
from preparacion_pwr3l.descubrimiento import clave_id
from tiempo_deteccion import evaluacion as evaluacion_008

DEFINICIONES = {
    "diagnostico_10s": (
        f"Corridas de evento de prueba con falla conocida cuya familia correcta se confirma (≥ 0,80 en τ − 1 y τ) "
        f"en ≤ {META_DIAGNOSTICO_S:g} s desde la falla; no detectada cuenta como incumplida (definición de 008)."
    ),
    "atws_3s": (
        f"ATWS de prueba reconocidos por la regla en ≤ {META_ATWS_S:g} s desde la demanda de disparo; no detectado "
        "cuenta como incumplido (definición de 008, aquí solo sobre el conjunto de prueba)."
    ),
    "errores_confianza_alta": (
        f"Corridas de prueba sin ningún segundo con una familia distinta de la real con p ≥ 0,80 en los {PRIMEROS_S} s "
        "siguientes a la falla (corridas de evento con falla conocida) o en toda la corrida con diagnóstico (NORM); "
        "diagnosticar NORM con p ≥ 0,80 después de la falla cuenta como error (definición de 005 y 009 sobre la "
        "recomendación integrada)."
    ),
}


def _porcentaje(dentro: int, total: int) -> str:
    return f"{dentro} de {total} ({100 * dentro / total:.0f} %)" if total else "no hay corridas"


def _meta(nombre: str, origen: str, dentro: int, total: int, **extra) -> Dict:
    return {
        "nombre": nombre, "definicion": DEFINICIONES[nombre], "origen": origen, "numerador": dentro,
        "denominador": total, "valor": _porcentaje(dentro, total),
        "cumple": (dentro == total) if total else "sin datos", **extra,
    }


def _por_corrida_filas(filas: List[Dict]) -> Dict[str, List[Dict]]:
    agrupadas = defaultdict(list)
    for fila in filas:
        agrupadas[fila["corrida"]].append(fila)
    return {k: sorted(v, key=lambda f: f["segundo"]) for k, v in agrupadas.items()}


# --- Indicadores por grupo ------------------------------------------------------------------------

def _indicadores(filas: List[Dict]):
    grupos: Dict[tuple, Dict] = {}
    corridas: Dict[tuple, set] = defaultdict(set)
    inciertas: Dict[str, int] = defaultdict(int)
    for f in filas:
        if f["fase"] == SIN_REFERENCIA:
            if f["segundo"] >= TAU_MIN_S:
                inciertas[f["corrida"]] += 1
            continue
        clave = (f["familia_real"], f["fase"])
        g = grupos.setdefault(clave, {
            "familia_real": clave[0], "fase": clave[1], "corridas": 0, "segundos": 0, "correcto": 0,
            "abstencion": 0, "error_confianza_alta": 0, "proc_coincide": 0, "proc_ninguno": 0,
            "proc_distinto": 0, "sin_diagnostico": 0,
        })
        corridas[clave].add(f["corrida"])
        if f["diagnostico"] == SIN_DIAGNOSTICO:
            g["sin_diagnostico"] += 1
            continue
        g["segundos"] += 1
        if f["diagnostico"] == INCIERTO:
            g["abstencion"] += 1
        elif f["diagnostico"] == f["familia_real_t"]:
            g["correcto"] += 1
        else:
            g["error_confianza_alta"] += 1
        g[{COINCIDE: "proc_coincide", NINGUNO: "proc_ninguno", DISTINTO: "proc_distinto"}[f["resultado_procedimiento"]]] += 1
    for clave, g in grupos.items():
        g["corridas"] = len(corridas[clave])
    ordenados = sorted(grupos.values(), key=lambda g: (g["familia_real"], g["fase"]))
    return ordenados, {"corridas": sorted(inciertas, key=clave_id), "segundos": sum(inciertas.values())}


# --- Por corrida ----------------------------------------------------------------------------------

def _errores_ventana(filas: List[Dict], corrida, falla, familia_real: str) -> Optional[Dict]:
    """Segundos con otra familia con p ≥ 0,80 en la ventana de la meta, y ramas equivocadas de la Etapa 2."""
    if familia_real != "NORM" and (falla is None or falla.incierta or falla.t is None):
        return None
    ventana = [f for f in filas if f["diagnostico"] != SIN_DIAGNOSTICO and (
        familia_real == "NORM" or falla.t <= f["segundo"] < falla.t + PRIMEROS_S)]
    familia_error = [f for f in ventana if f["diagnostico"] not in (INCIERTO, familia_real)]
    ramas = 0
    if corrida.clase in ("LOCA", "LOCAC"):
        ramas = sum(1 for f in ventana if f["rama"] in ("LOCA", "LOCAC") and f["rama"] != corrida.clase)
    return {"segundos": len(familia_error), "ramas_equivocadas": ramas}


def _primera_correcta(filas: List[Dict], falla) -> Optional[float]:
    if falla is None or falla.incierta or falla.t is None:
        return None
    for f in filas:
        if (f["fase"] == DESDE_FALLA and f["resultado_procedimiento"] == COINCIDE
                and f["procedimiento"] != NINGUN_PROCEDIMIENTO):
            return round(f["segundo"] - falla.t, 6)
    return None


def _por_corrida(c: Componentes, por_corrida: Dict[str, List[Dict]], resultados_008, explicaciones: Dict) -> List[Dict]:
    por_008 = {r.corrida: r for r in resultados_008}
    metodos = defaultdict(lambda: {"shap": 0, "oclusion": 0})
    for r in explicaciones["registros"]:
        if r.get("diagnostico") != "NO_APLICA" and r.get("metodo") in ("shap", "oclusion"):
            metodos[r["corrida"]][r["metodo"]] += 1
    filas_resultado = []
    for corrida in c.pruebas:
        filas = por_corrida[corrida.id]
        familia_real = FAMILIA_DE_CLASE[corrida.clase]
        falla = c.fallas.get(corrida.id)
        regla = c.resultados_regla.get(corrida.id)
        errores = _errores_ventana(filas, corrida, falla, familia_real)
        r008 = por_008[corrida.id]
        atws = r008.atws
        filas_resultado.append({
            "corrida": corrida.id, "clase_real": corrida.clase,
            "t_falla": falla.t if falla is not None else None,
            "fuente_falla": falla.fuente if falla is not None else None,
            "incierta": bool(falla is not None and falla.incierta),
            "t_inicio_evento": c.inicios.get(corrida.id),
            "t_demanda": regla.t_demanda if regla is not None else None,
            "t_decision_atws": regla.t_decision if regla is not None else None,
            "decision_atws_final": regla.recomendacion if regla is not None else "sin demanda",
            "tiempo_diagnostico_s": r008.tiempo_diagnostico_s,
            "tiempo_atws_desde_demanda_s": atws.tiempo_desde_demanda_s if atws is not None else None,
            "primera_recomendacion_correcta_s": _primera_correcta(filas, falla),
            "segundos_conflicto_atws": sum(1 for f in filas if f["conflicto_atws"]),
            "errores_confianza_alta_30s": None if errores is None else errores["segundos"],
            "ramas_equivocadas_30s": None if errores is None else errores["ramas_equivocadas"],
            "explicaciones_shap": metodos[corrida.id]["shap"],
            "explicaciones_oclusion": metodos[corrida.id]["oclusion"],
        })
    return filas_resultado


# --- Metas ----------------------------------------------------------------------------------------

def _diagnostico_desde_filas(c: Componentes, por_corrida: Dict[str, List[Dict]]) -> int:
    """Corridas de evento con falla conocida cuya familia se confirma en ≤ 10 s, calculado directamente de las filas."""
    dentro = 0
    for corrida in c.pruebas:
        falla = c.fallas.get(corrida.id)
        familia = FAMILIA_DE_CLASE[corrida.clase]
        if familia == "NORM" or falla is None or falla.incierta or falla.t is None:
            continue
        for f in por_corrida[corrida.id]:
            if f["confirmada"] == familia and f["segundo"] - 1 >= falla.t:
                dentro += int(f["segundo"] - falla.t <= META_DIAGNOSTICO_S)
                break
    return dentro


def _atws_desde_resultados(c: Componentes) -> int:
    return sum(1 for r in c.resultados_regla.values()
               if r.es_atws and r.recomendacion == POSIBLE_ATWS and r.t_deteccion_demanda is not None
               and r.t_deteccion_demanda <= META_ATWS_S)


def _metas(c: Componentes, por_corrida: Dict[str, List[Dict]], resultados_008, por_corrida_resumen: List[Dict]) -> Dict:
    esperadas = evaluacion_008.metas(resultados_008)
    diagnostico, atws = esperadas["diagnostico_10s"], esperadas["atws_3s"]["solo_prueba"]
    evaluables = [r for r in por_corrida_resumen if r["errores_confianza_alta_30s"] is not None]
    sin_error = [r for r in evaluables if r["errores_confianza_alta_30s"] == 0]
    con_error = sorted((r["corrida"] for r in evaluables if r["errores_confianza_alta_30s"] > 0), key=clave_id)
    ramas = sorted((r["corrida"] for r in evaluables if r["ramas_equivocadas_30s"]), key=clave_id)
    return {
        "diagnostico_10s": _meta(
            "diagnostico_10s", "008", diagnostico["dentro"], diagnostico["total"],
            coincide_con_008=_diagnostico_desde_filas(c, por_corrida) == diagnostico["dentro"]),
        "atws_3s": _meta(
            "atws_3s", "008", atws["dentro"], atws["total"],
            coincide_con_008=_atws_desde_resultados(c) == atws["dentro"]),
        "errores_confianza_alta": _meta(
            "errores_confianza_alta", "005 y 009", len(sin_error), len(evaluables), corridas_con_error=con_error,
            inciertas_no_evaluadas=sorted((r["corrida"] for r in por_corrida_resumen if r["errores_confianza_alta_30s"] is None),
                                          key=clave_id),
            rama_equivocada={"definicion": f"Corridas LOCA o LOCAC con la rama de la Etapa 2 decidida con p ≥ 0,80 y "
                                           f"equivocada en los {PRIMEROS_S} s siguientes a la falla",
                             "corridas": ramas, "numerador": len(ramas),
                             "denominador": sum(1 for r in evaluables if r["clase_real"] in ("LOCA", "LOCAC"))}),
    }


# --- Regla de ATWS, Etapa 2 y alertas ---------------------------------------------------------------

def _regla(c: Componentes, por_corrida: Dict[str, List[Dict]]) -> Dict:
    regla = [c.resultados_regla[x.id] for x in c.pruebas if x.id in c.resultados_regla]
    atws = [r for r in regla if r.es_atws]
    otras = [r for r in regla if not r.es_atws]
    conflictos = {k: sum(1 for f in v if f["conflicto_atws"]) for k, v in por_corrida.items()}
    return {
        "atws_prueba": len(atws), "reconocidos": sum(1 for r in atws if r.recomendacion == POSIBLE_ATWS),
        "no_atws_prueba": len(otras), "falsas_alarmas": sum(1 for r in otras if r.recomendacion == POSIBLE_ATWS),
        "corridas_falsa_alarma": sorted((r.id for r in otras if r.recomendacion == POSIBLE_ATWS), key=clave_id),
        "conflicto_segundos": sum(conflictos.values()),
        "corridas_con_conflicto": sorted((k for k, n in conflictos.items() if n), key=clave_id),
        "umbral_pwnt_pct": round(c.regla.umbral, 6), "espera_s": c.regla.espera,
    }


def _etapa2(c: Componentes, por_corrida: Dict[str, List[Dict]]) -> Dict:
    cuenta = {"segundos_loca_desde_falla": 0, "rama_correcta": 0, "rama_equivocada": 0, "uncertain": 0, "no_corrio": 0}
    for corrida in c.pruebas:
        if corrida.clase not in ("LOCA", "LOCAC"):
            continue
        for f in por_corrida[corrida.id]:
            if f["fase"] != DESDE_FALLA or f["diagnostico"] == SIN_DIAGNOSTICO:
                continue
            cuenta["segundos_loca_desde_falla"] += 1
            if f["diagnostico"] != "LOCA":
                cuenta["no_corrio"] += 1
            elif f["rama"] == "UNCERTAIN":
                cuenta["uncertain"] += 1
            elif f["rama"] == corrida.clase:
                cuenta["rama_correcta"] += 1
            else:
                cuenta["rama_equivocada"] += 1
    return cuenta


def _segundos_con(filas: List[Dict], campo: str, tipo: str) -> set:
    return {f["segundo"] for f in filas if tipo in (f[campo] or "").split("+")}


def _alertas(c: Componentes, por_corrida: Dict[str, List[Dict]]):
    filas_alerta, antes_demanda, en_norm = [], 0, 0
    desde_demanda = []
    for corrida in c.pruebas:
        filas = por_corrida[corrida.id]
        regla = c.resultados_regla.get(corrida.id)
        t_demanda = regla.t_demanda if regla is not None else None
        if t_demanda is not None:
            desde_demanda += [f for f in filas if f["segundo"] >= t_demanda]
        for tipo in ("DNBR", "PCT"):
            est, real = _segundos_con(filas, "alerta_est", tipo), _segundos_con(filas, "alerta_real", tipo)
            previas = sum(1 for s in est | real if t_demanda is None or s < t_demanda)
            antes_demanda += previas
            if FAMILIA_DE_CLASE[corrida.clase] == "NORM":
                en_norm += len(est | real)
            filas_alerta.append({
                "corrida": corrida.id, "clase_real": corrida.clase, "tipo": tipo, "t_demanda": t_demanda,
                "segundos_alerta_est": len(est), "segundos_alerta_real": len(real),
                "aciertos": len(est & real), "falsas_alarmas": len(est - real), "omisiones": len(real - est),
                "primera_est_s": min(est) if est else None, "primera_real_s": min(real) if real else None,
                "alertas_antes_demanda": previas,
            })
    resumen = {
        "corridas": len(c.pruebas),
        "con_demanda": sum(1 for x in c.pruebas if c.resultados_regla.get(x.id) and c.resultados_regla[x.id].t_demanda is not None),
        "con_alerta_est": len({a["corrida"] for a in filas_alerta if a["segundos_alerta_est"]}),
        "con_alerta_real": len({a["corrida"] for a in filas_alerta if a["segundos_alerta_real"]}),
        "aciertos": sum(a["aciertos"] for a in filas_alerta), "falsas_alarmas": sum(a["falsas_alarmas"] for a in filas_alerta),
        "omisiones": sum(a["omisiones"] for a in filas_alerta),
        "alertas_en_norm": en_norm, "alertas_antes_demanda": antes_demanda,
        "dnbr_est_min_desde_demanda": min((f["dnbr_est"] for f in desde_demanda), default=None),
        "dnbr_real_min_desde_demanda": min((f["dnbr_real"] for f in desde_demanda), default=None),
        "pct_est_max_desde_demanda": max((f["pct_est"] for f in desde_demanda), default=None),
        "pct_real_max_desde_demanda": max((f["pct_real"] for f in desde_demanda), default=None),
        "limites": {"dnbr_menor_que": DNBR_LIMITE, "pct_mayor_que_c": PCT_LIMITE},
    }
    return filas_alerta, resumen


# --- Limitaciones ---------------------------------------------------------------------------------

def _limitaciones(c: Componentes, resumen: Dict) -> List[Dict]:
    familias = [FAMILIA_DE_CLASE[x.clase] for x in c.pruebas]
    n = len(c.pruebas)
    lista = [
        ("Pocas corridas de prueba: "
         f"{n} en total ({familias.count('NORM')} NORM, {familias.count('LOCA')} LOCA o LOCAC y "
         f"{familias.count('TRANS')} transitorios con disparo, TRIP_OK o ATWS); las proporciones son orientativas, "
         "no estadísticas.", "todos los indicadores", True),
        (f"Los límites térmicos de alerta (DNBR < {DNBR_LIMITE:g} y PCT > {PCT_LIMITE:g} °C) son propuestos y siguen sin "
         "validar con la experta.", "alertas térmicas", True),
        ("La estimación térmica es poco fiable en régimen ATWS (012); la causa no se ha verificado en esta evaluación.",
         "alertas térmicas en ATWS", False),
        ("Los sensores redundantes (lazos A y B) pueden repartirse el aporte de una misma señal, por lo que un "
         "sensor ausente de la explicación no significa que no sea relevante.", "explicaciones", True),
        ("La explicación no es causal: los sensores señalados explican la decisión del modelo, no la causa física "
         "del evento.", "explicaciones", True),
        ("Hay dos referencias de tiempo: el instante de la falla (indicadores y metas de 008) y el inicio del evento "
         "(instantes explicados de 015); cada indicador indica cuál usa.", "indicadores y explicaciones", True),
        ("La tabla de procedimientos y el procedimiento esperado por clase son propuestas sin validar con la experta; "
         "en ATWS se espera FR-S.1 desde la falla, aunque la regla solo decide tras la demanda de disparo más su espera.",
         "coincidencia de procedimiento", True),
    ]
    alertas = resumen["alertas_resumen"]
    if alertas["con_demanda"] and not (alertas["con_alerta_est"] or alertas["con_alerta_real"]):
        lista.append((
            "Ninguna corrida de prueba alcanzó los límites térmicos propuestos, ni con la estimación ni con las curvas "
            f"reales (desde la demanda: DNBR real mínimo {alertas['dnbr_real_min_desde_demanda']:.3f}, PCT real máximo "
            f"{alertas['pct_real_max_desde_demanda']:.1f} °C): el contraste de alertas no tiene casos positivos y no "
            "demuestra que las alertas funcionen.", "alertas térmicas", True))
    etapa2 = resumen["etapa2"]
    if etapa2["segundos_loca_desde_falla"] and etapa2["no_corrio"]:
        lista.append((
            f"En cascada, la Etapa 2 solo se ejecuta si la Etapa 1 diagnostica LOCA con p ≥ 0,80: en "
            f"{etapa2['no_corrio']} de {etapa2['segundos_loca_desde_falla']} segundos de corridas LOCA o LOCAC "
            "posteriores a la falla no se ejecutó.", "rama de la Etapa 2", True))
    regla = resumen["regla_atws"]
    if regla["conflicto_segundos"]:
        lista.append((
            f"En {regla['conflicto_segundos']} segundos la regla de ATWS dijo «posible ATWS» y la Etapa 1 no "
            "diagnosticó TRANS; se mantiene la tabla fija de procedimientos y se registra el conflicto sin "
            "resolverlo.", "procedimiento recomendado", True))
    inciertas = resumen["sin_referencia"]["corridas"]
    if inciertas:
        lista.append((
            f"En {len(inciertas)} corrida(s) ({', '.join(inciertas)}) el instante de la falla es incierto: se informan "
            "aparte y no entran en los indicadores antes y desde la falla ni en las metas de 008.",
            "indicadores por grupo", True))
    if resumen["explicaciones"]["oclusion"] and not resumen["explicaciones"]["shap"]:
        lista.append(("SHAP no se usó: todas las explicaciones son por oclusión y no hay contraste entre métodos.",
                      "explicaciones", True))
    return [{"texto": t, "alcance": a, "causa_verificada": v} for t, a, v in lista]


# --- Resumen --------------------------------------------------------------------------------------

def resumir(c: Componentes, filas: List[Dict], explicaciones: Dict) -> Dict:
    """Indicadores por grupo, resultado por corrida, regla de ATWS, metas, alertas y limitaciones."""
    por_corrida = _por_corrida_filas(filas)
    resultados_008 = evaluacion_008.resultados_por_corrida(
        [(x, "test") for x in c.pruebas], lineas_de_filas(filas), c.fallas, c.atws)
    indicadores, sin_referencia = _indicadores(filas)
    por_corrida_resumen = _por_corrida(c, por_corrida, resultados_008, explicaciones)
    alertas, alertas_resumen = _alertas(c, por_corrida)
    n = len(c.pruebas)
    resumen = {
        "corridas": n,
        "orientativo": f"Con {n} corridas de prueba las proporciones son orientativas, no estadísticas.",
        "indicadores": indicadores, "sin_referencia": sin_referencia, "por_corrida": por_corrida_resumen,
        "regla_atws": _regla(c, por_corrida), "etapa2": _etapa2(c, por_corrida),
        "metas": _metas(c, por_corrida, resultados_008, por_corrida_resumen),
        "alertas": alertas, "alertas_resumen": alertas_resumen,
        "explicaciones": {
            "shap": explicaciones["por_metodo"]["shap"], "oclusion": explicaciones["por_metodo"]["oclusion"],
            "omitidos": explicaciones["omitidos"], "esperados": explicaciones["esperados"],
            "shap_disponible": explicaciones["usar_shap"],
        },
        "aviso": AVISO, "aviso_limite": AVISO_LIMITE,
    }
    resumen["limitaciones"] = _limitaciones(c, resumen)
    return resumen
