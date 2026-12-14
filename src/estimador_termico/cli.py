"""Línea de órdenes: entrena y evalúa la FNN-SELU con penalización física sobre PWR 3L (012)."""
import argparse
import importlib.util
import io
import json
import shutil
import sys
import tempfile
from dataclasses import dataclass, field
from importlib import metadata
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np

from estimador_termico.caracteristicas import (
    ajustar_escalador,
    aplicar_escalador,
    extraer_caracteristicas_causales,
    extraer_objetivos,
    invertir_objetivos,
    transformar_objetivos,
    validar_modo_dnbr,
)
from estimador_termico.config import (
    ARTEFACTOS,
    AVISO,
    DNBR_ACOTADO,
    DNBR_PISO_FISICO,
    HIPERPARAMETROS,
    MODO_DNBR_DEFECTO,
    MODOS_DNBR,
    OBJETIVOS,
    PCT_PISO_FISICO,
    PISO_STD_ENTRADA,
    PISO_STD_OBJETIVO,
    SALIDA_POR_DEFECTO,
    SEMILLA,
)
from estimador_termico.evaluacion import construir_reporte, evaluar_conjunto, formatear_reporte
from preparacion_pwr3l.config import CONJUNTOS, ORIGEN_POR_DEFECTO, VARIABLES_ENTRADA
from preparacion_pwr3l.descubrimiento import ErrorDatos
from preparacion_pwr3l.grupos import formar_grupos
from preparacion_pwr3l.lectura import cargar_corridas
from preparacion_pwr3l.particion import repartir
from preparacion_pwr3l.verificacion import ErrorFuga, verificar_reparto


@dataclass(eq=False)
class Ejecucion:
    """Resultado completo de una corrida de entrenamiento y evaluación térmica."""

    modelo: object
    configuracion: Dict
    datos_evaluacion: Dict
    artefactos: Dict[str, bytes] = field(default_factory=dict)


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
        prog="entrenar-estimador-termico",
        description="Entrena y evalúa la FNN-SELU con penalización física para DNBR y PCT en PWR 3L.",
    )
    parser.add_argument("--origen", default=ORIGEN_POR_DEFECTO, help="carpeta PWR 3L (solo lectura)")
    parser.add_argument("--salida", default=SALIDA_POR_DEFECTO, help="carpeta donde se publican los artefactos")
    parser.add_argument(
        "--modo-dnbr",
        choices=MODOS_DNBR,
        default=MODO_DNBR_DEFECTO,
        help="representación de DNBR: log(DNBR) o acotado [1.0, 5.0]",
    )
    parser.add_argument("--semilla", type=int, default=SEMILLA, help="semilla reproducible")
    parser.add_argument("--epocas", type=int, default=HIPERPARAMETROS["epocas"], help="máximo de épocas")
    parser.add_argument(
        "--lambda-pinn",
        type=float,
        default=HIPERPARAMETROS["lambda_pinn"],
        help="peso de la penalización física PINN",
    )
    return parser


def _version() -> str:
    try:
        return metadata.version("preparacion-datos")
    except metadata.PackageNotFoundError:
        return "desconocida"


def entrenar_modelo(
    origen,
    modo_dnbr: str = MODO_DNBR_DEFECTO,
    semilla: int = SEMILLA,
    epocas: int = HIPERPARAMETROS["epocas"],
    lambda_pinn: float = HIPERPARAMETROS["lambda_pinn"],
) -> Ejecucion:
    """Prepara características causales sin fuga, ajusta escaladores en train y entrena la FNN-SELU."""
    import torch

    from estimador_termico.entrenamiento import MuestrasTermicas, entrenar, predecir

    validar_modo_dnbr(modo_dnbr)
    corridas = cargar_corridas(origen)
    reparto = repartir(formar_grupos(corridas), semilla)
    verificar_reparto(corridas, reparto)

    n_in = len(VARIABLES_ENTRADA)
    x_causales = {}
    y_fisicos = {}
    y_transformados = {}
    for conjunto in CONJUNTOS:
        for c in reparto.corridas[conjunto]:
            x_causales[c.id] = extraer_caracteristicas_causales(c.serie[:, :n_in])
            y_fis = extraer_objetivos(c.serie)
            y_fisicos[c.id] = y_fis
            y_transformados[c.id] = transformar_objetivos(y_fis, modo_dnbr=modo_dnbr)

    x_train_raw = np.vstack([x_causales[c.id] for c in reparto.corridas["train"]])
    y_train_trans = np.vstack([y_transformados[c.id] for c in reparto.corridas["train"]])

    escalador_x = ajustar_escalador(x_train_raw, piso_std=PISO_STD_ENTRADA)
    escalador_y = ajustar_escalador(y_train_trans, piso_std=PISO_STD_OBJETIVO)

    muestras: Dict[str, MuestrasTermicas] = {}
    for conjunto in CONJUNTOS:
        cs = reparto.corridas[conjunto]
        x_por_c = {c.id: aplicar_escalador(escalador_x, x_causales[c.id], clip=10.0) for c in cs}
        y_fis_c = {c.id: y_fisicos[c.id] for c in cs}
        clases_c = {c.id: c.clase for c in cs}
        x_cat = np.vstack([x_por_c[c.id] for c in cs])
        y_norm_cat = np.vstack(
            [aplicar_escalador(escalador_y, y_transformados[c.id], clip=None) for c in cs]
        )
        muestras[conjunto] = MuestrasTermicas(
            x=x_cat,
            y_norm=y_norm_cat,
            x_por_corrida=x_por_c,
            y_fisico_por_corrida=y_fis_c,
            clases_por_corrida=clases_c,
        )

    hiperparametros = dict(HIPERPARAMETROS, epocas=epocas, lambda_pinn=float(lambda_pinn))
    resultado = entrenar(
        muestras["train"].x,
        muestras["train"].y_norm,
        muestras["val"].x,
        muestras["val"].y_norm,
        escalador_y=escalador_y,
        modo_dnbr=modo_dnbr,
        hiperparametros=hiperparametros,
        semilla=semilla,
    )

    predicciones_fisicas = {}
    for conjunto in ("val", "test"):
        pred_c = {}
        for cid, x_c in muestras[conjunto].x_por_corrida.items():
            pred_norm = predecir(resultado.modelo, x_c)
            pred_trans = pred_norm * escalador_y.escala + escalador_y.media
            pred_c[cid] = invertir_objetivos(pred_trans, modo_dnbr=modo_dnbr)
        predicciones_fisicas[conjunto] = pred_c

    configuracion = {
        "aviso": AVISO,
        "modo_dnbr": modo_dnbr,
        "objetivos": list(OBJETIVOS),
        "variables_entrada": list(VARIABLES_ENTRADA),
        "dimension_caracteristicas": int(x_train_raw.shape[-1]),
        "dnbr_acotado": list(DNBR_ACOTADO),
        "dnbr_piso_fisico": DNBR_PISO_FISICO,
        "pct_piso_fisico": PCT_PISO_FISICO,
        "hiperparametros": hiperparametros,
        "semilla": semilla,
        "escalador_x": {
            "media": [float(v) for v in escalador_x.media],
            "escala": [float(v) for v in escalador_x.escala],
            "filas_ajuste": int(escalador_x.filas_ajuste),
        },
        "escalador_y": {
            "media": [float(v) for v in escalador_y.media],
            "escala": [float(v) for v in escalador_y.escala],
            "filas_ajuste": int(escalador_y.filas_ajuste),
        },
        "mejor_epoca": resultado.mejor_epoca,
        "mejor_val_mse": resultado.mejor_val_mse,
        "historial": resultado.historial,
        "tiempos": resultado.tiempos,
        "hardware": resultado.hardware,
        "muestras": {conjunto: len(muestras[conjunto].x) for conjunto in CONJUNTOS},
        "corridas": {conjunto: [c.id for c in reparto.corridas[conjunto]] for conjunto in CONJUNTOS},
        "version": _version(),
    }

    buffer = io.BytesIO()
    torch.save(resultado.modelo.state_dict(), buffer)
    artefactos = {
        "modelo.pt": buffer.getvalue(),
        "modelo.json": json.dumps(configuracion, ensure_ascii=False, indent=2).encode("utf-8"),
    }
    datos_evaluacion = {
        "muestras": muestras,
        "predicciones_fisicas": predicciones_fisicas,
    }
    return Ejecucion(resultado.modelo, configuracion, datos_evaluacion, artefactos)


def agregar_reporte(ejecucion: Ejecucion) -> str:
    """Evalúa validación y prueba en unidades físicas y genera `reporte.json` y `reporte.txt`."""
    cfg = ejecucion.configuracion
    muestras = ejecucion.datos_evaluacion["muestras"]
    preds = ejecucion.datos_evaluacion["predicciones_fisicas"]

    eval_val = evaluar_conjunto(
        muestras["val"].y_fisico_por_corrida,
        preds["val"],
        muestras["val"].clases_por_corrida,
    )
    eval_test = evaluar_conjunto(
        muestras["test"].y_fisico_por_corrida,
        preds["test"],
        muestras["test"].clases_por_corrida,
    )
    reporte = construir_reporte(cfg["modo_dnbr"], cfg, eval_val, eval_test)
    texto = formatear_reporte(reporte)
    ejecucion.artefactos["reporte.json"] = json.dumps(reporte, ensure_ascii=False, indent=2).encode("utf-8")
    ejecucion.artefactos["reporte.txt"] = texto.encode("utf-8")
    return texto


def publicar(salida, artefactos: Dict[str, bytes]) -> None:
    """Publicación atómica mediante directorio temporal en `salida`."""
    salida = Path(salida)
    salida.parent.mkdir(parents=True, exist_ok=True)
    temporal = Path(tempfile.mkdtemp(prefix=f".{salida.name}-", dir=salida.parent))
    try:
        for nombre, contenido in artefactos.items():
            (temporal / nombre).write_bytes(contenido)
        salida.mkdir(exist_ok=True)
        for nombre in artefactos:
            (temporal / nombre).replace(salida / nombre)
    finally:
        shutil.rmtree(temporal, ignore_errors=True)


def main(argv: Optional[List[str]] = None) -> int:
    _tolerar_consolas_limitadas()
    argumentos = _crear_parser().parse_args(argv)
    if not _torch_disponible():
        print(
            'ERROR: falta PyTorch: pip install -e ".[modelo]" '
            "(CPU: --index-url https://download.pytorch.org/whl/cpu)",
            file=sys.stderr,
        )
        return 3
    try:
        ejecucion = entrenar_modelo(
            argumentos.origen,
            modo_dnbr=argumentos.modo_dnbr,
            semilla=argumentos.semilla,
            epocas=argumentos.epocas,
            lambda_pinn=argumentos.lambda_pinn,
        )
        texto = agregar_reporte(ejecucion)
        publicar(argumentos.salida, {n: c for n, c in ejecucion.artefactos.items() if n in ARTEFACTOS})
    except (ErrorDatos, ErrorFuga, ValueError, FileNotFoundError) as error:
        print(error, file=sys.stderr)
        return 1
    except OSError as error:
        print(f"ERROR: no se pudo escribir en {argumentos.salida}: {error}", file=sys.stderr)
        return 1
    print(texto, end="")
    return 0
