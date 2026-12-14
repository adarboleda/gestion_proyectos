"""Tablas, JSON y reporte legible de las explicaciones (015).

Todo se calcula a partir de los registros de la evaluación, ordenados de forma determinista; solo
`tiempos.csv` depende de la máquina. Los resultados desfavorables se publican igual que los favorables.
"""
import csv
import io
import json
import re
from typing import Dict, List, Sequence

import numpy as np

from explicabilidad.config import (
    ARTEFACTOS,
    AVISO,
    AVISO_LIMITE,
    AVISO_REPORTE,
    K_SENSORES,
    NSAMPLES,
    PARES_REDUNDANTES,
    SORTEOS_AZAR,
)
from explicabilidad.evaluacion import resumen_sensores, tabla_acuerdo, tabla_fidelidad, tabla_tiempos

ETAPAS = {"etapa1": "Etapa 1 (familia del evento)", "etapa2": "Etapa 2 (rama del LOCA)"}

COLUMNAS = {
    "explicaciones.csv": ["etapa", "corrida", "clase_real", "instante_s", "diagnostico", "clase_explicada",
                          "metodo", "motivo_metodo", "rango", "sensor", "aporte", "frase"],
    "resumen_sensores.csv": ["etapa", "familia_real", "metodo", "sensor", "veces_entre_primeros",
                             "diagnosticos", "frecuencia", "aporte_medio"],
    "fidelidad.csv": ["etapa", "metodo", "familia_real", "diagnosticos", "caida_media_top",
                      "caida_media_azar", "fraccion_supera_azar"],
    "acuerdo.csv": ["etapa", "familia_real", "diagnosticos", "coincidencia_media", "correlacion_media"],
    "tiempos.csv": ["etapa", "metodo", "n", "mediana_s", "p95_s"],
}


def _orden_id(rid: str):
    numero = re.sub(r"\D", "", str(rid))
    return (int(numero) if numero else 0, str(rid))


def _clave_registro(r: Dict):
    return (r["etapa"], _orden_id(r["corrida"]), r["instante_s"], r["metodo"],
            0 if r.get("principal") else 1, r.get("clase_explicada", ""))


def _formato(valor) -> str:
    if isinstance(valor, (float, np.floating)):
        return f"{float(valor):.6f}"
    return str(valor)


def _csv(nombre: str, filas: Sequence[Dict]) -> str:
    salida = io.StringIO()
    escritor = csv.writer(salida, lineterminator="\n")
    columnas = COLUMNAS[nombre]
    escritor.writerow(columnas)
    for fila in filas:
        escritor.writerow([_formato(fila[c]) for c in columnas])
    return salida.getvalue()


def _filas_explicaciones(registros: Sequence[Dict]) -> List[Dict]:
    filas = []
    for r in registros:
        base = {
            "etapa": r["etapa"], "corrida": r["corrida"], "clase_real": r["clase_real"],
            "instante_s": r["instante_s"], "diagnostico": r["diagnostico"],
            "clase_explicada": r["clase_explicada"], "metodo": r["metodo"],
            "motivo_metodo": r.get("motivo_metodo", ""),
        }
        principales = r.get("principales") or []
        if principales:
            for rango, p in enumerate(principales, start=1):
                filas.append({**base, "rango": rango, "sensor": p["sensor"], "aporte": float(p["aporte"]),
                              "frase": f"{p['frase']} {AVISO_REPORTE}"})
        else:
            texto = r.get("frase_resumen") or "Ningún sensor se destaca."
            filas.append({**base, "rango": 0, "sensor": "", "aporte": "", "frase": f"{texto} {AVISO_REPORTE}"})
    return filas


def _limpiar(valor):
    """Convierte tipos de numpy a tipos básicos para serializar sin perder precisión."""
    if isinstance(valor, dict):
        return {str(k): _limpiar(v) for k, v in valor.items()}
    if isinstance(valor, (list, tuple)):
        return [_limpiar(v) for v in valor]
    if isinstance(valor, np.generic):
        return valor.item()
    return valor


def _limitaciones(configuracion: Dict) -> List[str]:
    pares = ", ".join(f"{a}/{b}" for a, b in PARES_REDUNDANTES)
    n = configuracion.get("corridas_prueba")
    cuantas = f" ({n})" if n is not None else ""
    return [
        f"Los sensores redundantes de los lazos A y B ({pares}) se reparten el aporte: un par puede aparecer "
        "con un solo sensor o con los dos, y la ausencia de uno no significa que no importe.",
        f"Hay pocas corridas de prueba{cuantas}: las frecuencias y fracciones son orientativas, no estadísticas.",
        "La explicación no es causal: indica qué sensores pesan en la decisión del modelo, no qué causó el "
        "evento en la planta.",
        "Ocluir un sensor es llevarlo a su valor de operación normal (mediana de las corridas NORM de "
        "entrenamiento); esa combinación puede no ser físicamente coherente con los demás sensores.",
        "Algunos sensores no tienen unidad documentada; su frase lo indica con «unidad no documentada».",
        "La Etapa 2 se explica sobre las corridas LOCA y LOCAC de prueba suponiendo una Etapa 1 ideal.",
    ]


def _coma(x: float, decimales: int = 3) -> str:
    return f"{x:.{decimales}f}".replace(".", ",")


def _lineas_sensores(resumen: Sequence[Dict], registros: Sequence[Dict]) -> List[str]:
    por_grupo: Dict = {}
    for f in resumen:
        por_grupo.setdefault((f["etapa"], f["familia_real"]), {}).setdefault(f["metodo"], []).append(f)
    lineas = []
    for (etapa, familia), por_metodo in sorted(por_grupo.items()):
        metodo = "shap" if "shap" in por_metodo else "oclusion"
        filas = sorted(por_metodo[metodo], key=lambda f: (-f["veces_entre_primeros"], f["sensor"]))[:3]
        partes = [f"{f['sensor']} ({f['veces_entre_primeros']}/{f['diagnosticos']}, aporte medio "
                  f"{_coma(f['aporte_medio'])})" for f in filas]
        lineas.append(f"  {ETAPAS[etapa]} — {familia} [{metodo}]: " + "; ".join(partes))
        ejemplo = next((r for r in registros if r.get("principal") and r["etapa"] == etapa
                        and r["familia_real"] == familia and r["metodo"] == metodo and r.get("frase_resumen")), None)
        if ejemplo:
            lineas.append(f"    Ejemplo ({ejemplo['corrida']}, t = {ejemplo['instante_s']} s): "
                          f"{ejemplo['frase_resumen']}")
    return lineas


def _lineas_fidelidad(filas: Sequence[Dict]) -> List[str]:
    lineas = []
    for f in filas:
        verbo = "supera al azar" if f["caida_media_top"] > f["caida_media_azar"] else "no supera al azar"
        lineas.append(
            f"  {ETAPAS[f['etapa']]} — {f['familia_real']} [{f['metodo']}] ({f['diagnosticos']} diagnósticos): "
            f"al ocluir los sensores señalados la probabilidad cae {_coma(f['caida_media_top'])} frente a "
            f"{_coma(f['caida_media_azar'])} al ocluir sensores al azar: {verbo}; "
            f"en {_coma(100 * f['fraccion_supera_azar'], 1)} % de los casos supera al azar.")
    return lineas


def _lineas_acuerdo(filas: Sequence[Dict]) -> List[str]:
    return [
        f"  {ETAPAS[f['etapa']]} — {f['familia_real']} ({f['diagnosticos']} diagnósticos): coinciden en promedio "
        f"{_coma(f['coincidencia_media'], 2)} de {K_SENSORES[f['etapa']]} sensores; correlación de Spearman "
        f"media {_coma(f['correlacion_media'], 2)}." for f in filas]


def _reporte(configuracion: Dict, shap_disponible: bool, tablas: Dict, registros, errores, limitaciones) -> str:
    c = configuracion
    lineas = ["EXPLICABILIDAD LOCAL DE LOS DIAGNÓSTICOS (015)", AVISO_REPORTE, AVISO, "",
              "Configuración",
              f"  Semilla: {c.get('semilla')}",
              f"  Instantes explicados: +{' s y +'.join(str(s) for s in c.get('instantes_s', []))} s desde el "
              f"inicio del evento; t = {c.get('instante_norm_s')} s en NORM.",
              f"  Corridas de prueba: {c.get('corridas_prueba')}."]
    if shap_disponible:
        lineas.append(f"  Método: SHAP (shap {c.get('shap')}) contrastado con oclusión; si SHAP falla se usa solo "
                      "oclusión y se registra el motivo.")
    else:
        lineas.append("  SHAP no se usó: todas las explicaciones son por oclusión y el acuerdo entre métodos "
                      "no se calculó.")
    lineas += ["", "Sensores que justifican cada diagnóstico (veces entre los primeros / diagnósticos)"]
    lineas += _lineas_sensores(tablas["resumen_sensores"], registros) or ["  Sin diagnósticos explicados."]
    lineas += ["", "Fidelidad frente al azar"]
    lineas += _lineas_fidelidad(tablas["fidelidad"]) or ["  Sin datos."]
    lineas += ["", "Acuerdo entre SHAP y oclusión"]
    lineas += (_lineas_acuerdo(tablas["acuerdo"]) if shap_disponible and tablas["acuerdo"]
               else ["  No calculado: no hubo explicaciones por SHAP que contrastar."])
    if errores:
        lineas += ["", "Explicaciones donde SHAP no se pudo usar"]
        lineas += [f"  {e['corrida']} a los {e['instante_s']} s: {e['motivo']}" for e in errores]
    lineas += ["", "Limitaciones"] + [f"  - {t}" for t in limitaciones]
    lineas += ["", AVISO_LIMITE, AVISO_REPORTE, ""]
    return "\n".join(lineas)


def construir_artefactos(resultado_e1: Dict, resultado_e2: Dict, configuracion: Dict) -> Dict[str, str]:
    """Une los resultados de las dos etapas y devuelve el texto de los siete archivos publicados."""
    registros = sorted(list(resultado_e1["registros"]) + list(resultado_e2["registros"]), key=_clave_registro)
    acuerdos = sorted(list(resultado_e1["acuerdos"]) + list(resultado_e2["acuerdos"]),
                      key=lambda a: (a["etapa"], _orden_id(a["corrida"]), a["instante_s"]))
    tiempos = list(resultado_e1["tiempos"]) + list(resultado_e2["tiempos"])
    errores = sorted(list(resultado_e1["errores"]) + list(resultado_e2["errores"]),
                     key=lambda e: (e.get("etapa", ""), _orden_id(e["corrida"]), e["instante_s"]))

    shap_disponible = bool(configuracion.get("usar_shap")) and any(r["metodo"] == "shap" for r in registros)
    tablas = {
        "resumen_sensores": resumen_sensores(registros),
        "fidelidad": tabla_fidelidad(registros),
        "acuerdo": tabla_acuerdo(acuerdos) if shap_disponible else [],
    }
    limitaciones = _limitaciones(configuracion)
    diagnosticos = len({(r["etapa"], r["corrida"], r["instante_s"]) for r in registros if r.get("principal")})
    nota = ("calculado entre SHAP y oclusión con los primeros "
            f"{K_SENSORES['etapa1']} sensores en la Etapa 1 y {K_SENSORES['etapa2']} en la Etapa 2"
            if shap_disponible else "no calculado: SHAP no se usó o no estuvo disponible")
    datos = {
        "aviso": AVISO, "aviso_limite": AVISO_LIMITE,
        "configuracion": dict(configuracion, k=dict(K_SENSORES), nsamples=NSAMPLES, sorteos_azar=SORTEOS_AZAR),
        "shap_disponible": shap_disponible, "acuerdo_nota": nota, "limitaciones": limitaciones,
        "errores_shap": errores, "diagnosticos": diagnosticos, "tablas": tablas,
        "registros": registros,
    }
    artefactos = {
        "explicaciones.csv": _csv("explicaciones.csv", _filas_explicaciones(registros)),
        "resumen_sensores.csv": _csv("resumen_sensores.csv", tablas["resumen_sensores"]),
        "fidelidad.csv": _csv("fidelidad.csv", tablas["fidelidad"]),
        "acuerdo.csv": _csv("acuerdo.csv", tablas["acuerdo"]),
        "tiempos.csv": _csv("tiempos.csv", tabla_tiempos(tiempos)),
        "explicabilidad.json": json.dumps(_limpiar(datos), ensure_ascii=False, indent=2) + "\n",
        "reporte.txt": _reporte(configuracion, shap_disponible, tablas, registros, errores, limitaciones),
    }
    assert set(artefactos) == set(ARTEFACTOS)
    return artefactos
