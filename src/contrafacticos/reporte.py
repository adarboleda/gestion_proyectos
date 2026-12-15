"""Generación de reportes estructurados JSON, TXT y CSV para contrafácticos (016)."""
import csv
import io
from typing import Dict, List

from contrafacticos.config import AVISO
from contrafacticos.perfiles import PerfilesClase


def construir_reporte_json(
    configuracion: Dict,
    perfiles: PerfilesClase,
    evaluacion: Dict,
) -> Dict:
    """Consolida la configuración, perfiles de entrenamiento y evaluación contrafáctica en JSON."""
    return {
        "aviso": AVISO,
        "configuracion": configuracion,
        "perfiles_entrenamiento": {
            "familias": list(perfiles.familias),
            "conteo_corridas": dict(perfiles.conteo_corridas),
            "corridas_train": list(perfiles.corridas_train),
        },
        "resumen_prueba": evaluacion["resumen_prueba"],
        "resultados": evaluacion["resultados"],
    }


def formatear_csv(resultados: List[Dict]) -> str:
    """Serializa la tabla resumen de resultados contrafácticos en formato CSV UTF-8."""
    buffer = io.StringIO()
    campos = [
        "corrida",
        "clase_real",
        "instante_s",
        "familia_original",
        "procedimiento_original",
        "atws_activo",
        "encontrado",
        "tipo_cambio",
        "num_variables",
        "variables",
        "alpha_necesario",
        "familia_contrafactual",
        "procedimiento_contrafactual",
        "verificado",
        "resuelto_hasta_k2",
    ]
    writer = csv.DictWriter(buffer, fieldnames=campos, lineterminator="\n")
    writer.writeheader()
    for r in resultados:
        writer.writerow(
            {
                "corrida": r["corrida"],
                "clase_real": r["clase_real"],
                "instante_s": r["instante_s"],
                "familia_original": r["familia_original"],
                "procedimiento_original": " ".join(r["procedimiento_original"]) or "-",
                "atws_activo": r["atws_activo"],
                "encontrado": r["encontrado"],
                "tipo_cambio": r["tipo_cambio"],
                "num_variables": r["num_variables"],
                "variables": " ".join(r["variables"]) or "-",
                "alpha_necesario": "" if r["alpha_necesario"] is None else r["alpha_necesario"],
                "familia_contrafactual": r["familia_contrafactual"] or "-",
                "procedimiento_contrafactual": (
                    " ".join(r["procedimiento_contrafactual"])
                    if r["procedimiento_contrafactual"]
                    else ("-" if r["procedimiento_contrafactual"] is None else "NORM/Sin EOP")
                ),
                "verificado": r["verificado"],
                "resuelto_hasta_k2": r["resuelto_hasta_k2"],
            }
        )
    return buffer.getvalue()


def formatear_reporte_texto(reporte: Dict) -> str:
    """Genera el reporte legible en español con comparación k <= 2 vs k > 2 y narrativas."""
    cfg = reporte.get("configuracion", {})
    res = reporte.get("resumen_prueba", {})
    lat = res.get("latencia_ms", {})
    perf = reporte.get("perfiles_entrenamiento", {})

    lineas = [
        "================================================================================",
        "             EXPLICACIONES CONTRAFÁCTICAS DE PROCEDIMIENTOS EOP (PWR 3L)",
        "================================================================================",
        f"Aviso: {reporte['aviso']}",
        f"Máximo de variables combinadas (k): {cfg.get('max_variables')} | Paso alpha: {cfg.get('alpha_step')}",
        f"Perfiles de entrenamiento sin fuga: {perf.get('conteo_corridas')}",
        "",
        "== Resumen sobre Conjunto de Prueba ==",
        f"  Instantes evaluados:                       {res.get('total_instantes', 0)}",
        f"  Contrafácticos encontrados (total):        {res.get('encontrados_total', 0)} ({res.get('cobertura_total', 0.0):.1%})",
        f"    - Cambio firme de procedimiento EOP:     {res.get('encontrados_cambio_procedimiento', 0)}",
        f"    - Paso a abstención (INCIERTO):          {res.get('encontrados_abstencion', 0)}",
        f"    - Sin contrafactual dentro de k máx:     {res.get('no_encontrados', 0)}",
        "",
        "== Comparación límite clásico (k <= 2) vs combinaciones de más de 2 variables ==",
        f"  Cobertura con hasta 2 variables (k <= 2):       {res.get('cobertura_hasta_2_variables', 0.0):.1%} (cambios firmes: {res.get('cambios_procedimiento_hasta_k2', 0)})",
        f"  Cobertura con más de 2 variables (k <= {cfg.get('max_variables')}):      {res.get('cobertura_con_mas_de_2_variables', 0.0):.1%} (cambios firmes: {res.get('cambios_procedimiento_con_mas_de_2', 0)})",
        f"  Ganancia adicional con k > 2 variables:         +{res.get('ganancia_mas_de_2_variables', 0.0):.1%} ({res.get('resueltos_solo_mas_de_2', 0)} casos resueltos solo con k >= 3)",
        f"  Distribución de soluciones por k:               {res.get('resueltos_por_k', {})}",
        f"  Latencia por explicación (ms):                  mediana={lat.get('mediana', 0.0):.1f} | p95={lat.get('p95', 0.0):.1f} | máx={lat.get('maxima', 0.0):.1f}",
        "",
        "== Detalle por Corrida e Instante ==",
    ]

    for r in reporte.get("resultados", []):
        lineas.append(f"[{r['corrida']} | {r['clase_real']} | t={r['instante_s']} s] {r['narrativa']}")

    lineas.append("")
    lineas.append("================================================================================")
    return "\n".join(lineas) + "\n"
