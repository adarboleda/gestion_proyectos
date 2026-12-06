"""Datos de la búsqueda, JSON y reporte de texto (contracts/salidas.md; FR-009, FR-011)."""
import json
import math
from typing import Dict, List, Optional

from busqueda_fnn.config import AVISO, REGIONES

DEFINICIONES = {
    "region_plena": "segundos con PWNT >= 0.98 * PWNT(t=0) de la corrida",
    "objetivos": {"dnbr": "DNBR acotado a [1, 5]", "pct": "TPCT (temperatura pico de la vaina) en °C"},
    "entradas": "26 variables medibles: x(t) - x(0) y media, máximo, mínimo y desviación acumulados en [0, t]",
    "mae": "media de |estimado - real| en las filas de la región",
    "rmse": "raíz de la media de (estimado - real)^2 en las filas de la región",
    "r2": "1 - suma (estimado - real)^2 / suma (real - media)^2 en la región; null si la varianza es nula",
    "error_combinado": ("(MAE_dnbr/σ_dnbr + MAE_pct/σ_pct)/2, con σ la desviación del objetivo en la misma región "
                        "en las corridas de entrenamiento de la partición"),
    "error_estandar": "desviación muestral entre particiones / sqrt(número de particiones completadas)",
    "diferencia_referencia": ("media por partición de (error de la referencia - error de la configuración); la mejora "
                              "es significativa si esa media es positiva y supera su error estándar"),
    "regla_eleccion": ("un error estándar en plena potencia: candidatas las configuraciones de la cuadrícula cuyo error "
                       "combinado medio no supera el del mejor más su error estándar; entre ellas, menor error combinado "
                       "global y luego menos parámetros; la referencia no se elige"),
}


def redondear(valor, clave: Optional[str] = None):
    """Redondea floats a 6 decimales (2 en `segundos`) en toda la estructura; NaN e infinitos → None."""
    if isinstance(valor, float):
        if not math.isfinite(valor):
            return None
        return round(valor, 2 if clave == "segundos" else 6)
    if isinstance(valor, dict):
        return {str(k): redondear(v, str(k)) for k, v in valor.items()}
    if isinstance(valor, (list, tuple)):
        return [redondear(v, clave) for v in valor]
    return valor


def _resultado(r) -> Dict:
    c = r.configuracion
    return {"configuracion": c.nombre, "ancho": c.ancho, "profundidad": c.profundidad, "referencia": c.referencia,
            "parametros": c.parametros, "particion": r.particion, "estado": r.estado, "filas": r.filas,
            "metricas": r.metricas, "escala": r.escala, "error_combinado": r.error_combinado, "segundos": r.segundos}


def construir_datos(configuracion: Dict, conteos: Dict[str, int], particiones: List[Dict], resultados: List,
                    resumenes: List[Dict], eleccion: Dict, comparacion: Dict, prueba_ids: List[str], finales: List) -> Dict:
    candidatas = set(eleccion["candidatas"])
    resumen = []
    for r in resumenes:
        fila = dict(r)
        fila["frente_a_referencia"] = comparacion.get(r["configuracion"], {})
        fila["candidata"] = r["configuracion"] in candidatas
        fila["elegida"] = r["configuracion"] == eleccion["elegida"]
        resumen.append(fila)
    modelos = []
    for r in finales:
        datos = _resultado(r)
        datos.pop("particion")
        modelos.append(datos)
    return redondear({
        "aviso": AVISO,
        "definiciones": DEFINICIONES,
        "configuracion": configuracion,
        "datos": {"corridas": conteos, "particiones": particiones},
        "resultados": [_resultado(r) for r in resultados],
        "resumen": resumen,
        "eleccion": eleccion,
        "prueba": {"corridas": list(prueba_ids), "modelos": modelos},
    })


def serializar_json(datos: Dict) -> str:
    return json.dumps(datos, ensure_ascii=False, indent=2) + "\n"


def _num(valor, decimales: int = 4) -> str:
    return "—" if valor is None else f"{valor:.{decimales}f}"


def _orden_plena(fila: Dict):
    media = fila["error_combinado"]["plena"]["media"]
    return (media is None, media if media is not None else 0.0, fila["parametros"])


def formatear_reporte(datos: Dict) -> str:
    conf, eleccion = datos["configuracion"], datos["eleccion"]
    lineas = [AVISO, "", "BÚSQUEDA DEL TAMAÑO DE LA RED FNN-SELU (PWR 3L, funcionalidad 012)", ""]
    corridas = datos["datos"]["corridas"]
    lineas.append(f"Datos: {corridas.get('train', 0)} corridas de entrenamiento, {corridas.get('val', 0)} de validación "
                  f"y {corridas.get('test', 0)} de prueba (reparto de 004, semilla {conf['semilla']}).")
    lineas.append(f"Validación cruzada: {conf['particiones']} particiones por grupos sobre entrenamiento + validación; "
                  f"{conf['epocas']} épocas, tasa {conf['tasa_aprendizaje']}, lotes de {conf['lote']}.")
    lineas.append("Región de plena potencia: " + DEFINICIONES["region_plena"] + "; DNBR acotado a [1, 5].")
    for p in datos["datos"]["particiones"]:
        lineas.append(f"  Partición {p['indice']}: {len(p['evaluacion'])} corridas evaluadas, "
                      f"{p['filas']['plena']} de {p['filas']['global']} filas a plena potencia")
    lineas += ["", "RESUMEN POR CONFIGURACIÓN (media entre particiones; EE = error estándar)",
               f"{'config':>8} {'parám.':>8} {'plena':>8} {'EE':>7} {'global':>8} {'EE':>7} "
               f"{'MAE DNBR':>9} {'MAE PCT':>8}  marca"]
    for fila in sorted(datos["resumen"], key=_orden_plena):
        ec = fila["error_combinado"]
        mae = fila["metricas"]["plena"]
        marca = "ELEGIDA" if fila["elegida"] else ("candidata" if fila["candidata"] else "")
        if fila["referencia"]:
            marca = "referencia (Qi Lu et al.)"
        if fila["particiones_completadas"] < fila["particiones_totales"]:
            marca = (marca + " " if marca else "") + f"con fallos ({fila['particiones_completadas']}/{fila['particiones_totales']})"
        lineas.append(f"{fila['configuracion']:>8} {fila['parametros']:>8} {_num(ec['plena']['media']):>8} "
                      f"{_num(ec['plena']['error_estandar']):>7} {_num(ec['global']['media']):>8} "
                      f"{_num(ec['global']['error_estandar']):>7} {_num(mae['dnbr']['mae']['media']):>9} "
                      f"{_num(mae['pct']['mae']['media'], 2):>8}  {marca}")
    lineas += ["", "ELECCIÓN", f"Regla: {eleccion['regla']}.",
               f"Mejor en plena potencia: {eleccion['mejor_plena']}; umbral (media + EE): {_num(eleccion['umbral'])}.",
               f"Candidatas: {', '.join(eleccion['candidatas'])}.",
               f"Configuración elegida: {eleccion['elegida']}.",
               f"Por error global se elegiría: {eleccion['por_error_global']} "
               f"({'coincide' if eleccion['coincide_con_global'] else 'no coincide'} con la elegida)."]
    referencia = eleccion.get("referencia") or "10x6"
    lineas += ["", f"COMPARACIÓN CON LA REFERENCIA {referencia} (Qi Lu et al., 10 neuronas por capa)",
               "Diferencia = error de la referencia − error de la configuración (positiva: la configuración es mejor)."]
    for fila in sorted(datos["resumen"], key=_orden_plena):
        if fila["referencia"]:
            continue
        frente = fila["frente_a_referencia"]
        partes = []
        for region in REGIONES:
            d = frente.get(region, {})
            signo = "supera 1 EE" if d.get("mejora_significativa") else "no supera 1 EE"
            partes.append(f"{region} {_num(d.get('diferencia_media'))} (EE {_num(d.get('error_estandar'))}, {signo})")
        lineas.append(f"  {fila['configuracion']:>8}: " + "; ".join(partes))
    if eleccion["referencia_igual_o_mejor"]:
        lineas.append(f"La referencia {referencia} es igual o mejor que la elegida en plena potencia: "
                      "el tamaño mayor no mejora el error donde el DNBR está cerca de su límite.")
    else:
        elegida = next(f for f in datos["resumen"] if f["elegida"])
        d = elegida["frente_a_referencia"].get("plena", {})
        lineas.append(f"La elegida mejora a la referencia en plena potencia en {_num(d.get('diferencia_media'))} "
                      f"(EE {_num(d.get('error_estandar'))}); la mejora "
                      f"{'supera' if d.get('mejora_significativa') else 'no supera'} un error estándar.")
    lineas += ["", f"PRUEBA (una sola evaluación, {len(datos['prueba']['corridas'])} corridas; modelos entrenados con "
               "entrenamiento + validación)"]
    for modelo in datos["prueba"]["modelos"]:
        if modelo["estado"] != "completado":
            lineas.append(f"  {modelo['configuracion']:>8}: fallido")
            continue
        m, ec = modelo["metricas"], modelo["error_combinado"]
        texto = []
        for region in REGIONES:
            if m.get(region) is None:
                texto.append(f"{region}: sin datos")
                continue
            texto.append(f"{region}: MAE DNBR {_num(m[region]['dnbr']['mae'])}, MAE PCT {_num(m[region]['pct']['mae'], 2)} °C, "
                         f"R² {_num(m[region]['dnbr']['r2'], 3)}/{_num(m[region]['pct']['r2'], 3)}, "
                         f"combinado {_num(ec[region])}")
        lineas.append(f"  {modelo['configuracion']:>8}: " + "; ".join(texto))
    lineas.append("Con tan pocas corridas de prueba, estas cifras tienen mucha incertidumbre; no cambian la elección.")
    fallidas = [f"{r['configuracion']} (partición {r['particion']})" for r in datos["resultados"] if r["estado"] != "completado"]
    lineas += ["", "CONFIGURACIONES O PARTICIONES FALLIDAS", ", ".join(fallidas) + "." if fallidas else "Ninguna."]
    return "\n".join(lineas) + "\n"

