"""Datos de la búsqueda, JSON y reporte de texto (contracts/salidas.md; FR-009, FR-011)."""
import csv
import io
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



# --- Tablas CSV (US3) ------------------------------------------------------------------------------

COLUMNAS_METRICAS = [f"{m}_{o}_{r}" for r in REGIONES for o in ("dnbr", "pct") for m in ("mae", "rmse", "r2")]
COLUMNAS_PARTICIONES = (["configuracion", "ancho", "profundidad", "referencia", "parametros", "particion", "estado",
                         "filas_plena", "filas_global"] + COLUMNAS_METRICAS
                        + ["error_combinado_plena", "error_combinado_global", "segundos"])
COLUMNAS_RESUMEN = [
    "configuracion", "ancho", "profundidad", "referencia", "parametros", "particiones_completadas",
    "error_combinado_plena_media", "error_combinado_plena_desv", "error_combinado_plena_ee",
    "error_combinado_global_media", "error_combinado_global_desv", "error_combinado_global_ee",
    "mae_dnbr_plena_media", "mae_pct_plena_media", "mae_dnbr_global_media", "mae_pct_global_media",
    "r2_dnbr_global_media", "r2_pct_global_media", "dif_ref_plena", "ee_dif_ref_plena", "mejora_ref_plena",
    "dif_ref_global", "ee_dif_ref_global", "mejora_ref_global", "candidata", "elegida",
]
COLUMNAS_PRUEBA = (["configuracion", "parametros", "filas_plena", "filas_global"] + COLUMNAS_METRICAS
                   + ["error_combinado_plena", "error_combinado_global"])


def _celda(valor) -> str:
    if valor is None:
        return ""
    if isinstance(valor, bool):
        return "si" if valor else "no"
    return str(valor)


def _csv(columnas: List[str], filas: List[Dict]) -> str:
    salida = io.StringIO()
    salida.write(f"# aviso: {AVISO}\n")
    escritor = csv.writer(salida, lineterminator="\n")
    escritor.writerow(columnas)
    for fila in filas:
        escritor.writerow([_celda(fila.get(c)) for c in columnas])
    return salida.getvalue()


def _aplanar_metricas(metricas: Optional[Dict]) -> Dict:
    plano = {}
    for region in REGIONES:
        for objetivo in ("dnbr", "pct"):
            for metrica in ("mae", "rmse", "r2"):
                valores = (metricas or {}).get(region) or {}
                plano[f"{metrica}_{objetivo}_{region}"] = (valores.get(objetivo) or {}).get(metrica)
    return plano


def _fila_modelo(r: Dict) -> Dict:
    fila = {k: r.get(k) for k in ("configuracion", "ancho", "profundidad", "referencia", "parametros", "particion",
                                  "estado", "segundos")}
    fila["filas_plena"], fila["filas_global"] = r["filas"]["plena"], r["filas"]["global"]
    fila.update(_aplanar_metricas(r["metricas"]))
    fila["error_combinado_plena"] = r["error_combinado"]["plena"]
    fila["error_combinado_global"] = r["error_combinado"]["global"]
    return fila


def serializar_particiones_csv(datos: Dict) -> str:
    return _csv(COLUMNAS_PARTICIONES, [_fila_modelo(r) for r in datos["resultados"]])


def serializar_resumen_csv(datos: Dict) -> str:
    filas = []
    for r in sorted(datos["resumen"], key=_orden_plena):
        fila = {k: r[k] for k in ("configuracion", "ancho", "profundidad", "referencia", "parametros",
                                  "particiones_completadas", "candidata", "elegida")}
        for region in REGIONES:
            ec = r["error_combinado"][region]
            fila[f"error_combinado_{region}_media"] = ec["media"]
            fila[f"error_combinado_{region}_desv"] = ec["desv"]
            fila[f"error_combinado_{region}_ee"] = ec["error_estandar"]
            for objetivo in ("dnbr", "pct"):
                fila[f"mae_{objetivo}_{region}_media"] = r["metricas"][region][objetivo]["mae"]["media"]
                fila[f"r2_{objetivo}_{region}_media"] = r["metricas"][region][objetivo]["r2"]["media"]
            frente = r["frente_a_referencia"].get(region, {})
            fila[f"dif_ref_{region}"] = frente.get("diferencia_media")
            fila[f"ee_dif_ref_{region}"] = frente.get("error_estandar")
            fila[f"mejora_ref_{region}"] = frente.get("mejora_significativa")
        filas.append(fila)
    return _csv(COLUMNAS_RESUMEN, filas)


def serializar_prueba_csv(datos: Dict) -> str:
    return _csv(COLUMNAS_PRUEBA, [_fila_modelo(m) for m in datos["prueba"]["modelos"]])
