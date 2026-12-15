"""Diccionario bilingüe ES/EN, procedimientos EOP, sensores y frases explicativas (017)."""
from typing import Dict, List

from consola_operador.config import AVISO_EN, AVISO_ES
from explicabilidad.catalogo import SENSORES, sensor as catalogo_sensor

SENSORES_EN: Dict[str, str] = {
    "P": "Primary pressure",
    "TAVG": "Primary average temperature",
    "THA": "Hot-leg temperature, loop A",
    "THB": "Hot-leg temperature, loop B",
    "TCA": "Cold-leg temperature, loop A",
    "TCB": "Cold-leg temperature, loop B",
    "WRCA": "Reactor coolant flow, loop A",
    "WRCB": "Reactor coolant flow, loop B",
    "LVPZ": "Pressurizer level",
    "LVCR": "Vessel level",
    "PWNT": "Neutron flux (nuclear power)",
    "PSGA": "Steam generator A pressure",
    "PSGB": "Steam generator B pressure",
    "NSGA": "Steam generator A narrow-range level",
    "NSGB": "Steam generator B narrow-range level",
    "WFWA": "Feedwater flow A",
    "WFWB": "Feedwater flow B",
    "WSTA": "Steam flow A",
    "WSTB": "Steam flow B",
    "TBLD": "Turbine load",
    "WHPI": "High-pressure safety injection flow",
    "WCHG": "Charging flow",
    "WECS": "Total ECCS flow",
    "PRB": "Containment pressure",
    "TRB": "Containment temperature",
    "RM1": "Containment air radiation monitor",
    "PWR": "Thermal power",
}

EOP_I18N: Dict[str, Dict[str, str]] = {
    "E-0": {
        "nombre_es": "Disparo del reactor o inyección de seguridad",
        "nombre_en": "Reactor trip or safety injection",
        "desc_es": "Verificar disparo del reactor, activación de inyección de seguridad y parámetros primarios del RCS.",
        "desc_en": "Verify reactor trip, safety-injection actuation, and primary RCS parameters.",
    },
    "E-1": {
        "nombre_es": "Pérdida de refrigerante primario o secundario",
        "nombre_en": "Loss of reactor or secondary coolant",
        "desc_es": "Monitorear inventario primario (LVCR), presión RCS (P), inyección ECCS (WHPI/WECS) y contención.",
        "desc_en": "Monitor primary inventory (LVCR), RCS pressure (P), ECCS injection (WHPI/WECS), and containment.",
    },
    "ES-1.2": {
        "nombre_es": "Enfriamiento y despresurización post-LOCA",
        "nombre_en": "Post-LOCA cooldown and depressurization",
        "desc_es": "Controlar enfriamiento y despresurización post-LOCA verificando subcooling (SCMA/SCMB) y temperatura de vaina (TPCT).",
        "desc_en": "Perform post-LOCA cooldown and depressurization while monitoring subcooling and peak cladding temperature (TPCT).",
    },
    "FR-S.1": {
        "nombre_es": "Respuesta a pérdida de subcriticidad (ATWS)",
        "nombre_en": "Response to loss of subcriticality (ATWS)",
        "desc_es": "Iniciar boración de emergencia e intentar inserción manual de barras ante demanda de reactor trip sin caída de flujo.",
        "desc_en": "Initiate emergency boration and attempt manual rod insertion following a reactor trip demand without flux drop.",
    },
    "NORM": {
        "nombre_es": "Sin procedimiento de emergencia",
        "nombre_en": "No emergency procedure required",
        "desc_es": "Operación normal estable dentro de setpoints nominales. Mantener vigilancia rutinaria.",
        "desc_en": "Stable normal operation within nominal setpoints. Maintain routine monitoring.",
    },
    "INCIERTO": {
        "nombre_es": "Revisión humana requerida",
        "nombre_en": "Human review required",
        "desc_es": "Ninguna familia alcanza el umbral mínimo de confianza (80 %). No se recomienda procedimiento automático.",
        "desc_en": "No family reaches the minimum confidence threshold (80%). No automatic procedure is suggested.",
    },
}

TEXTOS: Dict[str, Dict[str, str]] = {
    "es": {
        "brandTitle": "Consola Consultiva del Operador · PWR 3L",
        "brandSub": "Demostración integral paso a paso (Etapa 1/2 · EOP · Alertas · FNN-SELU · XAI)",
        "banner": AVISO_ES,
        "langLabel": "EN",
        "runLabel": "Simulación de prueba",
        "timeLabel": "Tiempo",
        "playBtn": "▶ Reproducir",
        "pauseBtn": "❚❚ Pausar",
        "prevBtn": "−1 s",
        "nextBtn": "+1 s",
        "resetBtn": "↺ Reiniciar",
        "speedLabel": "Velocidad",
        "diagTitle": "Diagnóstico Actual",
        "stage1Label": "Etapa 1 (Familia)",
        "stage2Label": "Etapa 2 (Rama LOCA)",
        "atwsLabel": "Regla ATWS",
        "atwsActive": "POSIBLE ATWS ACTIVO",
        "atwsInactive": "Sin ATWS",
        "probsTitle": "Probabilidades Softmax",
        "eopTitle": "Procedimiento EOP Recomendado",
        "eopNote": "Propuesta determinista pendiente de validación experta; el operador decide.",
        "alertsTitle": "Alertas Térmicas (post-reactor trip)",
        "alertsEmpty": "Sin alertas térmicas activas hasta el instante actual.",
        "alertsLimit": "Umbrales indicativos (setpoint): DNBR < 1.30 | PCT > 1204 °C (solo t ≥ disparo)",
        "tripTimeLabel": "Demanda de reactor trip",
        "noTrip": "Sin demanda",
        "curvesTitle": "Curvas Térmicas en Tiempo Real (FNN-SELU vs Simulador)",
        "dnbrChartTitle": "Margen DNBR(t)",
        "pctChartTitle": "Temperatura Pico de Vaina PCT(t) [°C]",
        "legEst": "Estimado FNN-SELU",
        "legReal": "Simulador (referencia)",
        "legLimit": "Setpoint indicativo",
        "contextTitle": "Variables Clave de Planta",
        "localXaiTitle": "Explicación Local — Sensores Influyentes",
        "localXaiSub": "Contribución positiva hacia la familia diagnosticada (método: {metodo})",
        "localXaiEmpty": "Sin diagnóstico firme o sin sensores destacados por encima del umbral mínimo en este tramo.",
        "cfXaiTitle": "Explicación Contrafáctica — ¿Qué tendría que cambiar?",
        "cfXaiSub": "Mínimos cambios físicos (incluyendo combinaciones k > 2) para cambiar el procedimiento EOP",
        "cfNotFound": "No se encontró contrafactual dentro de las combinaciones evaluadas.",
        "noApply": "NO APLICA",
        "uncertain": "INCIERTO",
        "normLabel": "NORM (Normal)",
        "locaLabel": "LOCA",
        "transLabel": "TRANS",
        "trueClassLabel": "Clase real",
        "eopE0Desc": EOP_I18N["E-0"]["desc_es"],
    },
    "en": {
        "brandTitle": "Operator Advisory Console · PWR 3L",
        "brandSub": "Step-by-step integrated demo (Stage 1/2 · EOP · Alerts · FNN-SELU · XAI)",
        "banner": AVISO_EN,
        "langLabel": "ES",
        "runLabel": "Test Simulation",
        "timeLabel": "Time",
        "playBtn": "▶ Play",
        "pauseBtn": "❚❚ Pause",
        "prevBtn": "−1 s",
        "nextBtn": "+1 s",
        "resetBtn": "↺ Reset",
        "speedLabel": "Speed",
        "diagTitle": "Current Diagnosis",
        "stage1Label": "Stage 1 (Family)",
        "stage2Label": "Stage 2 (LOCA Branch)",
        "atwsLabel": "ATWS Rule",
        "atwsActive": "POSSIBLE ATWS ACTIVE",
        "atwsInactive": "No ATWS",
        "probsTitle": "Softmax Probabilities",
        "eopTitle": "Recommended EOP Procedure",
        "eopNote": "Deterministic proposal pending expert validation; operator validates and decides.",
        "alertsTitle": "Thermal Alerts (post-reactor trip)",
        "alertsEmpty": "No active thermal alerts up to current time.",
        "alertsLimit": "Advisory setpoints: DNBR < 1.30 | PCT > 1204 °C (only t ≥ reactor trip)",
        "tripTimeLabel": "Reactor trip demand",
        "noTrip": "No demand",
        "curvesTitle": "Real-Time Thermal Curves (FNN-SELU vs Simulator)",
        "dnbrChartTitle": "DNBR(t) Margin",
        "pctChartTitle": "Peak Cladding Temperature PCT(t) [°C]",
        "legEst": "FNN-SELU Estimate",
        "legReal": "Simulator (reference)",
        "legLimit": "Advisory setpoint",
        "contextTitle": "Key Plant Signals",
        "localXaiTitle": "Local Explanation — Influential Sensors",
        "localXaiSub": "Positive contribution toward the diagnosed family (method: {metodo})",
        "localXaiEmpty": "No firm diagnosis or no sensors exceeding minimum contribution threshold here.",
        "cfXaiTitle": "Counterfactual Explanation — What would need to change?",
        "cfXaiSub": "Minimum physical changes (including combinations k > 2) to change the EOP procedure",
        "cfNotFound": "No counterfactual found within the evaluated variable combinations.",
        "noApply": "NOT APPLICABLE",
        "uncertain": "UNCERTAIN",
        "normLabel": "NORM (Normal)",
        "locaLabel": "LOCA",
        "transLabel": "TRANS",
        "trueClassLabel": "True class",
        "eopE0Desc": EOP_I18N["E-0"]["desc_en"],
    },
}


def catalogo_sensores_i18n() -> Dict[str, Dict[str, str]]:
    """Mapa completo de sensores con nombre en español, inglés y unidad física."""
    return {
        var: {
            "es": info.nombre,
            "en": SENSORES_EN.get(var, info.nombre),
            "unidad": info.unidad,
        }
        for var, info in SENSORES.items()
    }


def traducir_frase_local_en(
    variable: str,
    aporte: float,
    clase: str,
    valor_inicial: float,
    valor_final: float,
    unidad: str,
    decimales: int = 1,
) -> str:
    """Construye la versión en inglés de una frase de explicación local de sensor."""
    nombre_en = SENSORES_EN.get(variable, variable)
    delta = valor_final - valor_inicial
    u = f" {unidad}" if unidad else ""
    if abs(delta) < 1e-6:
        mov = f"remained stable near {valor_final:.{decimales}f}{u}"
    elif delta > 0:
        mov = f"rose by {abs(delta):.{decimales}f}{u} (from {valor_inicial:.{decimales}f} to {valor_final:.{decimales}f}{u})"
    else:
        mov = f"dropped by {abs(delta):.{decimales}f}{u} (from {valor_inicial:.{decimales}f} to {valor_final:.{decimales}f}{u})"
    return f"{nombre_en} ({variable}) {mov}; pushes toward {clase} ({aporte:+.3f})."


def traducir_contrafactico_bilingue(cf: Dict) -> Dict[str, str]:
    """Devuelve versión en español e inglés para la narrativa contrafáctica."""
    frase_es = str(cf.get("narrativa", ""))
    if not cf.get("encontrado"):
        frase_en = (
            f"No counterfactual found within the searched combinations to alter "
            f"{cf.get('familia_original', 'diagnosis')}."
        )
        if cf.get("atws_activo"):
            frase_en += " ATWS note: deterministic FR-S.1 rule runs in parallel after reactor trip demand."
        return {"frase_es": frase_es, "frase_en": frase_en}

    partes: List[str] = []
    for c in cf.get("cambios", []):
        var = c["variable"]
        nombre_en = SENSORES_EN.get(var, var)
        dec = int(c.get("decimales", catalogo_sensor(var).decimales))
        u = f" {c['unidad']}" if c.get("unidad") else ""
        if c["direccion"] == "mantener":
            partes.append(f"{nombre_en} ({var}) remained at {c['valor_final_original']:.{dec}f}{u}")
        else:
            verbo = "rose" if c["direccion"] == "subir" else "dropped"
            partes.append(
                f"{nombre_en} ({var}) {verbo} by {abs(c['delta_final']):.{dec}f}{u} "
                f"(from {c['valor_final_original']:.{dec}f} to {c['valor_final_contrafactual']:.{dec}f}{u})"
            )

    proc_orig = ", ".join(cf.get("procedimiento_original") or []) or cf.get("familia_original", "-")
    proc_cf_list = cf.get("procedimiento_contrafactual")
    fam_cf = cf.get("familia_contrafactual")
    if fam_cf == "INCIERTO":
        dest = "Human review (UNCERTAIN)"
    elif not proc_cf_list:
        dest = "No EOP (NORM)"
    else:
        dest = f"{fam_cf} [{', '.join(proc_cf_list)}]"

    tipo = "procedure change" if cf.get("tipo_cambio") == "cambio_procedimiento" else "abstention"
    alpha_pct = float(cf.get("alpha_necesario") or 0.0) * 100.0
    frase_en = (
        f"Counterfactual ({tipo}, k={cf.get('num_variables', 0)}, α={alpha_pct:.0f}%): "
        f"if {'; '.join(partes)}, recommendation would shift from [{proc_orig}] to {dest}."
    )
    if cf.get("atws_activo"):
        frase_en += " ATWS note: deterministic FR-S.1 rule runs in parallel based on reactor trip demand and neutron flux."

    return {"frase_es": frase_es, "frase_en": frase_en}
