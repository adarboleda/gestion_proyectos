"""Línea de órdenes `evaluar-fase4`: evalúa el asistente de la Fase 4 sobre todo el conjunto de prueba (016).

cargar componentes (verifica fuga) → línea de tiempo → explicaciones → resumen → publicar los ocho archivos
juntos de forma atómica → imprimir el reporte consultivo.
"""
import argparse
import importlib.util
import sys
import time
from typing import List, Optional

from evaluacion_fase4.componentes import ErrorFuga, ErrorModelo, cargar_componentes
from evaluacion_fase4.config import MODELOS_POR_DEFECTO, SALIDA_POR_DEFECTO, SEMILLA
from evaluacion_fase4.explicaciones import explicar_instantes
from evaluacion_fase4.linea_tiempo import armar_linea_tiempo
from evaluacion_fase4.reporte import construir_artefactos
from evaluacion_fase4.resumen import resumir
from preparacion_datos.salida import publicar
from preparacion_pwr3l.config import ORIGEN_POR_DEFECTO
from preparacion_pwr3l.descubrimiento import ErrorDatos


def _disponible(modulo: str) -> bool:
    return importlib.util.find_spec(modulo) is not None


def _tolerar_consolas_limitadas() -> None:
    for flujo in (sys.stdout, sys.stderr):
        try:
            flujo.reconfigure(errors="replace")
        except (AttributeError, ValueError, OSError):
            pass


def _crear_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="evaluar-fase4",
        description="Evalúa el asistente de la Fase 4 (Etapas 1 y 2, regla de ATWS, procedimiento, alertas térmicas y "
                    "explicación) sobre las corridas de prueba de PWR 3L. Recomendación consultiva.",
    )
    parser.add_argument("--origen", default=ORIGEN_POR_DEFECTO, help="carpeta PWR 3L (solo lectura)")
    parser.add_argument("--modelos", default=MODELOS_POR_DEFECTO,
                        help="carpeta con etapa1/, etapa2/ y estimador_termico/ (modelo.pt y modelo.json)")
    parser.add_argument("--salida", default=SALIDA_POR_DEFECTO, help="carpeta donde se publican las salidas")
    parser.add_argument("--semilla", type=int, default=SEMILLA, help="semilla del reparto y de SHAP (la de los modelos)")
    parser.add_argument("--sin-shap", action="store_true", help="explica solo por oclusión (el respaldo)")
    return parser


def ejecutar(argumentos) -> str:
    """Carga, verifica, evalúa y publica; devuelve el texto del reporte."""
    inicio = time.perf_counter()
    usar_shap = not argumentos.sin_shap
    if usar_shap and not _disponible("shap"):
        print("AVISO: la biblioteca shap no está instalada; se explica solo por oclusión "
              '(pip install -e ".[explicabilidad]").', file=sys.stderr)
        usar_shap = False
    componentes = cargar_componentes(argumentos.origen, argumentos.modelos, argumentos.semilla)
    filas = armar_linea_tiempo(componentes)
    explicaciones = explicar_instantes(componentes, filas, usar_shap)
    resumen = resumir(componentes, filas, explicaciones)
    componentes.tiempos.append({"etapa": "total", "componente": "evaluacion_completa",
                                "segundos": time.perf_counter() - inicio})
    archivos = construir_artefactos(componentes, filas, explicaciones, resumen)
    publicar(argumentos.salida, {nombre: texto.encode("utf-8") for nombre, texto in archivos.items()})
    return archivos["reporte.txt"]


def main(argv: Optional[List[str]] = None) -> int:
    _tolerar_consolas_limitadas()
    argumentos = _crear_parser().parse_args(argv)
    if not _disponible("torch"):
        print('ERROR: falta PyTorch: pip install -e ".[modelo]" '
              "(CPU: --index-url https://download.pytorch.org/whl/cpu)", file=sys.stderr)
        return 3
    try:
        texto = ejecutar(argumentos)
    except (ErrorDatos, ErrorFuga, ErrorModelo) as error:
        print(error, file=sys.stderr)
        return 1
    except ValueError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    except OSError as error:
        print(f"ERROR: no se pudo leer o escribir: {error}", file=sys.stderr)
        return 1
    print(texto, end="")
    return 0
