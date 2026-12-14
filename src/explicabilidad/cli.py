"""Línea de órdenes `explicar-diagnostico`: explica los diagnósticos de prueba de las Etapas 1 y 2 (015)."""
import argparse
import importlib.util
import sys
from importlib import metadata
from typing import Dict, List, Optional

import numpy as np

from clasificador_etapa1.eventos import inicios_evento
from clasificador_etapa2.canales import INDICE_PWNT, canales_corrida, leer_pwr
from explicabilidad.config import (
    ETAPA1_POR_DEFECTO,
    ETAPA2_POR_DEFECTO,
    INSTANTE_NORM_S,
    INSTANTES_S,
    SALIDA_POR_DEFECTO,
    SEMILLA,
)
from explicabilidad.evaluacion import evaluar_etapa1, evaluar_etapa2
from explicabilidad.referencia import referencia_etapa1, referencia_etapa2, verificar_modelo
from explicabilidad.reporte import construir_artefactos
from preparacion_datos.salida import publicar
from preparacion_pwr3l.config import ORIGEN_POR_DEFECTO, PASOS
from preparacion_pwr3l.descubrimiento import ErrorDatos
from preparacion_pwr3l.lectura import cargar_corridas
from preparacion_pwr3l.verificacion import ErrorFuga


def _crear_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="explicar-diagnostico",
        description="Indica qué sensores justifican cada diagnóstico de las Etapas 1 y 2 de PWR 3L, con SHAP "
                    "y un método de respaldo por oclusión. Explicación consultiva.",
    )
    parser.add_argument("--origen", default=ORIGEN_POR_DEFECTO, help="carpeta PWR 3L (solo lectura)")
    parser.add_argument("--etapa1", default=ETAPA1_POR_DEFECTO, help="carpeta con modelo.pt y modelo.json de la Etapa 1")
    parser.add_argument("--etapa2", default=ETAPA2_POR_DEFECTO, help="carpeta con modelo.pt y modelo.json de la Etapa 2")
    parser.add_argument("--salida", default=SALIDA_POR_DEFECTO, help="carpeta donde se publican las salidas")
    parser.add_argument("--semilla", type=int, default=SEMILLA, help="semilla de SHAP y de los sorteos de azar")
    parser.add_argument("--sin-shap", action="store_true", help="fuerza el respaldo por oclusión (sin contraste)")
    return parser


def _tolerar_consolas_limitadas() -> None:
    for flujo in (sys.stdout, sys.stderr):
        try:
            flujo.reconfigure(errors="replace")
        except (AttributeError, ValueError, OSError):
            pass


def _disponible(modulo: str) -> bool:
    return importlib.util.find_spec(modulo) is not None


def _version_shap() -> Optional[str]:
    try:
        return metadata.version("shap")
    except metadata.PackageNotFoundError:
        return None


def _cargar(cargador, carpeta, nombre: str):
    """Carga un modelo guardado; los fallos de archivo o de contenido salen como `ValueError` en español."""
    try:
        return cargador(carpeta)
    except FileNotFoundError as error:
        raise ValueError(
            f"No se encontró el modelo guardado de la {nombre} en «{carpeta}» (faltan modelo.pt o modelo.json): "
            f"{error.filename or error}. Entrénelo con su comando de entrenamiento."
        ) from error
    except (KeyError, RuntimeError, TypeError) as error:
        raise ValueError(f"El modelo guardado de la {nombre} en «{carpeta}» no es válido: {error}.") from error


def series_etapa2(origen, corridas) -> Dict[str, np.ndarray]:
    """Series crudas (300, 2) de PWR y PWNT de cada corrida de rama (LOCA o LOCAC), por id."""
    return {
        c.id: np.column_stack([leer_pwr(origen, c), np.asarray(c.serie[:PASOS, INDICE_PWNT], dtype=np.float64)])
        for c in corridas
    }


def _verificar_cruce(config1: Dict, config2: Dict) -> None:
    """Una corrida de prueba de la Etapa 2 no puede ser de entrenamiento ni validación de la Etapa 1."""
    previas = set(config1["corridas"]["train"]) | set(config1["corridas"]["val"])
    violaciones = [f"la corrida {rid} es de prueba en la Etapa 2 y de entrenamiento o validación en la Etapa 1"
                   for rid in sorted(set(config2["corridas"]["test"]) & previas)]
    if violaciones:
        raise ErrorFuga(violaciones)


def ejecutar(argumentos) -> str:
    """Carga, verifica, explica y publica; devuelve el texto del reporte."""
    from clasificador_etapa1.prediccion import cargar as cargar_etapa1
    from clasificador_etapa2.prediccion import cargar as cargar_etapa2

    usar_shap = not argumentos.sin_shap
    if usar_shap and not _disponible("shap"):
        print("AVISO: la biblioteca shap no está instalada; se explica solo por oclusión "
              '(pip install -e ".[explicabilidad]").', file=sys.stderr)
        usar_shap = False

    corridas = cargar_corridas(argumentos.origen)
    clasificador1 = _cargar(cargar_etapa1, argumentos.etapa1, "Etapa 1")
    clasificador2 = _cargar(cargar_etapa2, argumentos.etapa2, "Etapa 2")
    config1, config2 = clasificador1.configuracion, clasificador2.configuracion
    verificar_modelo(corridas, config1)
    verificar_modelo(corridas, config2)
    _verificar_cruce(config1, config2)

    referencia1 = referencia_etapa1(corridas, config1)
    # La Etapa 2 solo lista ramas; sus corridas NORM de entrenamiento son las de la Etapa 1 (mismo reparto).
    referencia2 = referencia_etapa2(corridas, dict(config2, corridas=config1["corridas"]),
                                    lambda c: canales_corrida(argumentos.origen, c))

    por_id = {c.id: c for c in corridas}
    pruebas1 = [por_id[i] for i in config1["corridas"]["test"]]
    pruebas2 = [por_id[i] for i in config2["corridas"]["test"]]
    inicios = inicios_evento(argumentos.origen, list({c.id: c for c in pruebas1 + pruebas2}.values()))
    series2 = series_etapa2(argumentos.origen, [c for c in pruebas2 if c.clase in ("LOCA", "LOCAC")])

    resultado1 = evaluar_etapa1(clasificador1, pruebas1, inicios, referencia1, semilla=argumentos.semilla,
                                usar_shap=usar_shap)
    resultado2 = evaluar_etapa2(clasificador2, series2, pruebas2, inicios, referencia2,
                                semilla=argumentos.semilla, usar_shap=usar_shap)
    configuracion = {
        "semilla": argumentos.semilla, "instantes_s": list(INSTANTES_S), "instante_norm_s": INSTANTE_NORM_S,
        "shap": _version_shap(), "usar_shap": usar_shap,
        "referencia": {"etapa1": list(referencia1.corridas), "etapa2": list(referencia2.corridas)},
        "corridas_prueba": len(pruebas1), "corridas_prueba_etapa2": len(pruebas2),
    }
    artefactos = construir_artefactos(resultado1, resultado2, configuracion)
    publicar(argumentos.salida, {nombre: texto.encode("utf-8") for nombre, texto in artefactos.items()})
    return artefactos["reporte.txt"]


def main(argv: Optional[List[str]] = None) -> int:
    _tolerar_consolas_limitadas()
    argumentos = _crear_parser().parse_args(argv)
    if not _disponible("torch"):
        print('ERROR: falta PyTorch: pip install -e ".[modelo]" '
              "(CPU: --index-url https://download.pytorch.org/whl/cpu)", file=sys.stderr)
        return 3
    try:
        texto = ejecutar(argumentos)
    except (ErrorDatos, ErrorFuga, ValueError) as error:
        print(error, file=sys.stderr)
        return 1
    except OSError as error:
        print(f"ERROR: no se pudo leer o escribir: {error}", file=sys.stderr)
        return 1
    print(texto, end="")
    return 0
