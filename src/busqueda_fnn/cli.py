"""Línea de órdenes: búsqueda del tamaño de la red FNN-SELU en PWR 3L (contracts/cli.md).

cargar → reparto sin fuga (004) y su verificación → particiones de entrenamiento + validación y su
verificación → 13 configuraciones × K particiones → resumen, elección (un error estándar) y comparación con
la referencia → entrenar la elegida y la referencia con entrenamiento + validación → evaluar una vez en
prueba → publicar todo junto → imprimir el reporte.
"""
import argparse
import importlib.util
import sys
from typing import List, Optional

from busqueda_fnn import busqueda, reporte
from busqueda_fnn.caracteristicas import plena_potencia
from busqueda_fnn.config import (
    ANCHOS,
    ARCHIVO_JSON,
    ARCHIVO_PARTICIONES,
    ARCHIVO_PRUEBA,
    ARCHIVO_REPORTE,
    ARCHIVO_RESUMEN,
    EPOCAS,
    LIMITES_DNBR,
    LOTE,
    PARTICIONES,
    PROFUNDIDADES,
    REFERENCIA,
    SALIDA_POR_DEFECTO,
    TASA_APRENDIZAJE,
    UMBRAL_PLENA,
    configuraciones,
)
from busqueda_fnn.metricas import comparar_con_referencia, elegir, resumir
from busqueda_fnn.particiones import formar_particiones, grupos_sin_prueba, verificar_particiones
from preparacion_datos.salida import publicar
from preparacion_pwr3l.config import ORIGEN_POR_DEFECTO, SEMILLA
from preparacion_pwr3l.descubrimiento import ErrorDatos
from preparacion_pwr3l.grupos import formar_grupos
from preparacion_pwr3l.lectura import cargar_corridas
from preparacion_pwr3l.particion import repartir
from preparacion_pwr3l.verificacion import ErrorFuga, verificar_reparto


def _torch_disponible() -> bool:
    return importlib.util.find_spec("torch") is not None


def _tolerar_consolas_limitadas() -> None:
    for flujo in (sys.stdout, sys.stderr):
        try:
            flujo.reconfigure(errors="replace")
        except (AttributeError, ValueError, OSError):
            pass


def _crear_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="buscar-tamano-fnn",
        description="Busca el tamaño de la red FNN-SELU que estima DNBR y PCT en PWR 3L, con validación cruzada "
                    "por grupos y elección por el error en plena potencia. Consultivo.",
    )
    parser.add_argument("--origen", default=ORIGEN_POR_DEFECTO, help="carpeta PWR 3L (solo lectura)")
    parser.add_argument("--salida", default=SALIDA_POR_DEFECTO, help="carpeta de resultados")
    parser.add_argument("--semilla", type=int, default=SEMILLA, help="semilla del reparto, las particiones y los entrenamientos")
    parser.add_argument("--epocas", type=int, default=EPOCAS, help="épocas de cada entrenamiento")
    parser.add_argument("--particiones", type=int, default=PARTICIONES, help="particiones de la validación cruzada (≥ 2)")
    return parser


def buscar(origen, semilla: int, epocas: int, k: int, registro=sys.stderr):
    """Ejecuta la búsqueda completa; devuelve (archivos a publicar, datos, texto del reporte)."""
    if k < 2:
        raise ValueError(f"--particiones debe ser al menos 2 (se pidió {k})")
    if epocas < 1:
        raise ValueError(f"--epocas debe ser al menos 1 (se pidió {epocas})")
    corridas = cargar_corridas(origen)
    if not any(c.estado == "usable" for c in corridas):
        raise ErrorDatos(str(origen), "no hay corridas usables")
    reparto = repartir(formar_grupos(corridas), semilla)
    verificar_reparto(corridas, reparto)
    particiones = formar_particiones(grupos_sin_prueba(reparto), k, semilla)
    verificar_particiones(particiones, reparto)
    por_id = {c.id: c for lista in reparto.corridas.values() for c in lista}

    lista = configuraciones()
    resultados = busqueda.validacion_cruzada(por_id, particiones, lista, epocas, semilla, registro)
    resumenes = resumir(resultados)
    eleccion = elegir(resumenes)
    comparacion = comparar_con_referencia(resumenes)

    elegida = next(c for c in lista if c.nombre == eleccion["elegida"])
    referencia = next(c for c in lista if c.referencia)
    entrenamiento_final = reparto.corridas["train"] + reparto.corridas["val"]
    prueba = reparto.corridas["test"]
    finales = busqueda.evaluar_final(entrenamiento_final, prueba, [elegida, referencia], epocas, semilla)

    configuracion = {
        "semilla": semilla, "particiones": k, "epocas": epocas, "tasa_aprendizaje": TASA_APRENDIZAJE, "lote": LOTE,
        "umbral_plena": UMBRAL_PLENA, "limites_dnbr": list(LIMITES_DNBR), "anchos": list(ANCHOS),
        "profundidades": list(PROFUNDIDADES), "referencia": {"ancho": REFERENCIA[0], "profundidad": REFERENCIA[1]},
    }
    conteos = {conjunto: len(lista_c) for conjunto, lista_c in reparto.corridas.items()}
    datos_particiones = []
    for p in particiones:
        plena = sum(int(plena_potencia(por_id[rid]).sum()) for rid in p.evaluacion)
        total = sum(len(por_id[rid].serie) for rid in p.evaluacion)
        datos_particiones.append({"indice": p.indice, "evaluacion": list(p.evaluacion),
                                  "grupos_evaluacion": list(p.grupos_evaluacion),
                                  "entrenamiento_n": len(p.entrenamiento), "filas": {"plena": plena, "global": total}})
    datos = reporte.construir_datos(configuracion, conteos, datos_particiones, resultados, resumenes, eleccion,
                                    comparacion, [c.id for c in prueba], finales)
    texto = reporte.formatear_reporte(datos)
    archivos = {
        ARCHIVO_JSON: reporte.serializar_json(datos),
        ARCHIVO_PARTICIONES: reporte.serializar_particiones_csv(datos),
        ARCHIVO_RESUMEN: reporte.serializar_resumen_csv(datos),
        ARCHIVO_PRUEBA: reporte.serializar_prueba_csv(datos),
        ARCHIVO_REPORTE: texto,
    }
    return archivos, datos, texto


def main(argv: Optional[List[str]] = None) -> int:
    _tolerar_consolas_limitadas()
    argumentos = _crear_parser().parse_args(argv)
    if not _torch_disponible():
        print('ERROR: falta PyTorch: pip install -e ".[modelo]" '
              "(CPU: --index-url https://download.pytorch.org/whl/cpu)", file=sys.stderr)
        return 3
    try:
        archivos, _, texto = buscar(argumentos.origen, argumentos.semilla, argumentos.epocas, argumentos.particiones)
        publicar(argumentos.salida, archivos)
    except (ErrorDatos, ErrorFuga) as error:
        print(error, file=sys.stderr)
        return 1
    except ValueError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    except OSError as error:
        print(f"ERROR: no se pudo escribir en {argumentos.salida}: {error}", file=sys.stderr)
        return 1
    print(texto, end="")
    return 0
