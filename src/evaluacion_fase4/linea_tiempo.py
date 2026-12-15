"""Línea de tiempo: la recomendación integrada del asistente en cada segundo de cada corrida de prueba (016).

En el segundo `t` solo se usan datos hasta `t`: la Etapa 1 ve su ventana de 30 s, la Etapa 2 la serie desde
cero hasta `t`, el estimador térmico características acumuladas, y la regla de ATWS solo cuenta desde el
segundo en que emite su decisión. Las curvas reales de DNBR y PCT se registran únicamente para contrastar
las alertas; nunca influyen en la recomendación.
"""
import time
from typing import Dict, List, Optional

import numpy as np

from clasificador_etapa1.config import FAMILIA_DE_CLASE, FAMILIAS
from clasificador_etapa1.muestras import inicio_entero
from evaluacion_fase4.componentes import Componentes
from evaluacion_fase4.config import (
    ANTES_FALLA,
    COINCIDE,
    DESDE_FALLA,
    DISTINTO,
    EN_ESPERA,
    INCIERTO,
    NINGUN_PROCEDIMIENTO,
    NINGUNO,
    NO_APLICA,
    POSIBLE_ATWS,
    SIN_ATWS,
    SIN_DEMANDA,
    SIN_DIAGNOSTICO,
    SIN_FALLA,
    SIN_REFERENCIA,
    TAU_MIN_S,
)
from explicabilidad.config import AVISO
from mapeo_eop.mapeo import alertas_termicas, procedimiento
from preparacion_pwr3l.config import VARIABLES, VARIABLES_ENTRADA
from preparacion_pwr3l.descubrimiento import Corrida
from tiempo_deteccion.reproduccion import LineaTiempo, reproducir

COL_DNBR = VARIABLES.index("DNBR")
COL_TPCT = VARIABLES.index("TPCT")


def estado_atws(resultado, segundo: int) -> str:
    """Estado de la regla de ATWS en `segundo`, con la información que ya tenía en ese segundo.

    `sin demanda` hasta la señal de disparo, `en espera` hasta el segundo de decisión (demanda + espera, hacia
    arriba) y desde ahí la decisión de la regla (`posible ATWS` o `sin ATWS`). `resultado` es el
    `regla_atws.regla.Resultado` de la corrida, o ``None`` si no hay.
    """
    if resultado is None or resultado.t_senal is None or segundo < resultado.t_senal:
        return SIN_DEMANDA
    if resultado.t_decision is not None and segundo < resultado.t_decision:
        return EN_ESPERA
    return resultado.recomendacion


def diagnostico_en(probabilidades, umbral: float) -> str:
    """Familia con probabilidad ≥ `umbral`, o `INCIERTO` si ninguna llega."""
    probabilidades = np.asarray(probabilidades, dtype=np.float64)
    mejor = int(np.argmax(probabilidades))
    return FAMILIAS[mejor] if float(probabilidades[mejor]) >= umbral else INCIERTO


def _texto_procedimiento(familia: str, atws: bool) -> str:
    procedimientos = procedimiento(familia, atws)["procedimientos"]
    return "+".join(procedimientos) if procedimientos else NINGUN_PROCEDIMIENTO


def _fase(corrida: Corrida, falla, segundo: int) -> str:
    if FAMILIA_DE_CLASE[corrida.clase] == "NORM":
        return SIN_FALLA
    if falla is None or falla.incierta or falla.t is None:
        return SIN_REFERENCIA
    return ANTES_FALLA if segundo < falla.t else DESDE_FALLA


def _resultado_procedimiento(diagnostico: str, recomendado: str, esperado: Optional[str]) -> Optional[str]:
    """`coincide`, `ninguno` o `distinto` (research §9); vacío sin diagnóstico o sin referencia."""
    if diagnostico == SIN_DIAGNOSTICO or esperado is None:
        return None
    if diagnostico == INCIERTO:
        return NINGUNO
    if recomendado == esperado:
        return COINCIDE
    return NINGUNO if recomendado == NINGUN_PROCEDIMIENTO else DISTINTO


def _tipos(dnbr_alerta: bool, pct_alerta: bool) -> str:
    return "+".join(t for t, hay in (("DNBR", dnbr_alerta), ("PCT", pct_alerta)) if hay)


def _alertas(dnbr, pct, t_demanda: Optional[float]):
    """Alerta de cada segundo («DNBR», «PCT», «DNBR+PCT» o «») con los límites de 014, solo desde la demanda."""
    t = np.arange(len(dnbr), dtype=np.float64)
    resultado = alertas_termicas(dnbr, pct, t, t_demanda)
    por_segundo: Dict[int, set] = {}
    for alerta in resultado["alertas"]:
        por_segundo.setdefault(int(alerta["t_s"]), set()).add(alerta["tipo"])
    return [_tipos("DNBR" in por_segundo.get(i, ()), "PCT" in por_segundo.get(i, ())) for i in range(len(dnbr))]


def _registrar(c: Componentes, etapa: str, componente: str, inicio: float) -> None:
    c.tiempos.append({"etapa": etapa, "componente": componente, "segundos": time.perf_counter() - inicio})


def _corrida(c: Componentes, corrida: Corrida, linea: LineaTiempo) -> List[Dict]:
    serie = np.asarray(corrida.serie, dtype=np.float64)
    pasos = len(serie)
    familia_real = FAMILIA_DE_CLASE[corrida.clase]
    falla = c.fallas.get(corrida.id)
    inicio = c.inicios.get(corrida.id)
    entero = inicio_entero(inicio) if inicio is not None and familia_real != "NORM" else None
    umbral = c.clasificador1.umbral
    regla = c.resultados_regla.get(corrida.id)

    reloj = time.perf_counter()
    estimado = c.estimador.estimar(serie[:, : len(VARIABLES_ENTRADA)])
    _registrar(c, "estimador_termico", "estimador_termico", reloj)
    dnbr, pct = np.asarray(estimado["dnbr"], dtype=np.float64), np.asarray(estimado["pct"], dtype=np.float64)
    t_demanda = regla.t_demanda if regla is not None else None
    alerta_est = _alertas(dnbr, pct, t_demanda)
    alerta_real = _alertas(serie[:, COL_DNBR], serie[:, COL_TPCT], t_demanda)

    indice = {int(tau): i for i, tau in enumerate(linea.tau)}
    filas, acumuladas, tiempo_regla, tiempo_etapa2 = [], 0, 0.0, 0.0
    for t in range(pasos):
        reloj = time.perf_counter()
        atws = estado_atws(regla, t)
        tiempo_regla += time.perf_counter() - reloj
        fase = _fase(corrida, falla, t)
        familia_t = {SIN_FALLA: "NORM", ANTES_FALLA: "NORM", DESDE_FALLA: familia_real, SIN_REFERENCIA: None}[fase]
        i = indice.get(t)
        if i is None:
            diagnostico, confirmada, probabilidades = SIN_DIAGNOSTICO, None, None
        else:
            probabilidades = linea.probabilidades[i]
            diagnostico, confirmada = diagnostico_en(probabilidades, umbral), linea.confirmada[i]
        rama, p_rama = None, (None, None)
        if diagnostico == "LOCA":
            reloj = time.perf_counter()
            decision = c.clasificador2.clasificar(c.series2[corrida.id][: t + 1], "LOCA")
            tiempo_etapa2 += time.perf_counter() - reloj
            rama = decision["recomendacion"]
            p = decision.get("probabilidades") or {}
            p_rama = (p.get("LOCA"), p.get("LOCAC"))
        elif diagnostico != SIN_DIAGNOSTICO:
            rama = NO_APLICA
        recomendado = (NINGUN_PROCEDIMIENTO if diagnostico == SIN_DIAGNOSTICO
                       else _texto_procedimiento(diagnostico, atws == POSIBLE_ATWS))
        if fase in (SIN_FALLA, ANTES_FALLA):
            esperado = NINGUN_PROCEDIMIENTO
        elif fase == DESDE_FALLA:
            esperado = _texto_procedimiento(familia_real, corrida.clase == "ATWS")
        else:
            esperado = None
        acumuladas += sum(1 for tipo in alerta_est[t].split("+") if tipo)
        filas.append({
            "corrida": corrida.id, "clase_real": corrida.clase, "familia_real": familia_real, "segundo": t,
            "desde_inicio_s": None if entero is None else t - entero, "fase": fase, "familia_real_t": familia_t,
            "p_NORM": None if probabilidades is None else float(probabilidades[0]),
            "p_LOCA": None if probabilidades is None else float(probabilidades[1]),
            "p_TRANS": None if probabilidades is None else float(probabilidades[2]),
            "diagnostico": diagnostico, "confirmada": confirmada, "rama": rama,
            "p_rama_LOCA": p_rama[0], "p_rama_LOCAC": p_rama[1],
            "decision_atws": atws, "procedimiento": recomendado,
            "revision_humana": diagnostico == INCIERTO,
            "conflicto_atws": atws == POSIBLE_ATWS and diagnostico != "TRANS",
            "procedimiento_esperado": esperado,
            "resultado_procedimiento": _resultado_procedimiento(diagnostico, recomendado, esperado),
            "dnbr_est": float(dnbr[t]), "pct_est": float(pct[t]),
            "dnbr_real": float(serie[t, COL_DNBR]), "pct_real": float(serie[t, COL_TPCT]),
            "alerta_est": alerta_est[t], "alerta_real": alerta_real[t],
            "alertas_acumuladas": acumuladas, "explicado": False, "aviso": AVISO if t == 0 else "",
        })
    c.tiempos.append({"etapa": "etapa2", "componente": "etapa2", "segundos": tiempo_etapa2})
    c.tiempos.append({"etapa": "regla_atws", "componente": "regla_atws", "segundos": tiempo_regla})
    return filas


def armar_linea_tiempo(c: Componentes) -> List[Dict]:
    """Una fila por corrida de prueba y segundo con la recomendación integrada (campos de `COLUMNAS_LINEA`)."""
    reloj = time.perf_counter()
    lineas = reproducir(c.clasificador1, c.pruebas, "test")
    _registrar(c, "etapa1", "etapa1", reloj)
    filas = []
    for corrida in c.pruebas:
        filas.extend(_corrida(c, corrida, lineas[corrida.id]))
    return filas


def lineas_de_filas(filas: List[Dict]) -> Dict[str, LineaTiempo]:
    """Reconstruye las líneas de tiempo de la Etapa 1 (como las de 008) a partir de las filas ya armadas."""
    por_corrida: Dict[str, List[Dict]] = {}
    for fila in filas:
        if fila["segundo"] >= TAU_MIN_S:
            por_corrida.setdefault(fila["corrida"], []).append(fila)
    return {
        corrida: LineaTiempo(
            corrida, "test", np.array([f["segundo"] for f in lista], dtype=np.int64),
            np.array([[f["p_NORM"], f["p_LOCA"], f["p_TRANS"]] for f in lista], dtype=np.float64),
            [f["confirmada"] or "" for f in lista],
        )
        for corrida, lista in por_corrida.items()
    }
