"""Línea de órdenes `explicar-contrafacticos`: explicaciones contrafácticas de EOP en PWR 3L (016)."""
import argparse
import csv
import importlib.util
import json
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Dict, List, Optional

from clasificador_etapa1.eventos import inicios_evento
from clasificador_etapa1.prediccion import cargar as cargar_etapa1
from contrafacticos.config import (
    ALPHA_STEP_DEFECTO,
    ARTEFACTOS,
    ETAPA1_POR_DEFECTO,
    INSTANTE_NORM_S,
    INSTANTES_EVENTO_S,
    MAX_VARIABLES_DEFECTO,
    REGLA_POR_DEFECTO,
    SALIDA_POR_DEFECTO,
    SEMILLA,
    TOP_CANDIDATAS_COMBO_DEFECTO,
)
from contrafacticos.evaluacion import evaluar_prueba
from contrafacticos.motor import MotorContrafactico
from contrafacticos.perfiles import construir_perfiles
from contrafacticos.reporte import construir_reporte_json, formatear_csv, formatear_reporte_texto
from preparacion_pwr3l.config import ORIGEN_POR_DEFECTO
from preparacion_pwr3l.descubrimiento import ErrorDatos
from preparacion_pwr3l.lectura import cargar_corridas
from preparacion_pwr3l.verificacion import ErrorFuga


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
        prog="explicar-contrafacticos",
        description="Calcula qué variables (incluyendo combinaciones k > 2) cambian el procedimiento EOP en PWR 3L.",
    )
    parser.add_argument("--origen", default=ORIGEN_POR_DEFECTO, help="carpeta PWR 3L (solo lectura)")
    parser.add_argument("--etapa1", default=ETAPA1_POR_DEFECTO, help="carpeta con modelo.pt y modelo.json de Etapa 1")
    parser.add_argument("--regla", default=REGLA_POR_DEFECTO, help="carpeta con evaluacion.csv de la regla ATWS (006)")
    parser.add_argument("--salida", default=SALIDA_POR_DEFECTO, help="carpeta donde se publican los artefactos")
    parser.add_argument("--max-variables", type=int, default=MAX_VARIABLES_DEFECTO, help="máximo k de variables combinadas")
    parser.add_argument("--alpha-step", type=float, default=ALPHA_STEP_DEFECTO, help="paso de interpolación en (0, 1]")
    parser.add_argument("--top-candidatas", type=int, default=TOP_CANDIDATAS_COMBO_DEFECTO, help="top de sensores para combos k>=2")
    parser.add_argument("--semilla", type=int, default=SEMILLA, help="semilla de reproducibilidad")
    return parser


def _leer_atws_opcional(ruta_regla: Path) -> Dict[str, bool]:
    archivo = ruta_regla / "evaluacion.csv"
    if not archivo.is_file():
        return {}
    with open(archivo, encoding="utf-8", newline="") as fh:
        return {
            fila["id"]: (fila.get("recomendacion") == "posible ATWS")
            for fila in csv.DictReader(fh)
        }


def publicar(salida, artefactos: Dict[str, bytes]) -> None:
    """Publica los artefactos atómicamente mediante carpeta temporal."""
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
    args = _crear_parser().parse_args(argv)
    if not _torch_disponible():
        print(
            'ERROR: falta PyTorch: pip install -e ".[modelo]" '
            "(CPU: --index-url https://download.pytorch.org/whl/cpu)",
            file=sys.stderr,
        )
        return 3
    try:
        corridas = cargar_corridas(args.origen)
        clasificador = cargar_etapa1(args.etapa1)
        inicios = inicios_evento(args.origen, corridas)
        perfiles = construir_perfiles(corridas, clasificador.configuracion, inicios=inicios)

        motor = MotorContrafactico(
            clasificador,
            perfiles,
            max_variables=args.max_variables,
            alpha_step=args.alpha_step,
            top_candidatas_combo=args.top_candidatas,
        )

        ids_test = set(clasificador.configuracion["corridas"]["test"])
        por_id = {c.id: c for c in corridas}
        corridas_test = [por_id[rid] for rid in sorted(ids_test) if rid in por_id]

        atws_mapa = _leer_atws_opcional(Path(args.regla))
        if not atws_mapa:
            atws_mapa = {c.id: (c.clase == "ATWS") for c in corridas_test}

        eval_res = evaluar_prueba(
            corridas_test,
            inicios,
            motor,
            atws_por_corrida=atws_mapa,
            instantes_evento_s=INSTANTES_EVENTO_S,
            instante_norm_s=INSTANTE_NORM_S,
        )

        cfg = {
            "etapa1": str(args.etapa1),
            "max_variables": int(args.max_variables),
            "alpha_step": float(args.alpha_step),
            "top_candidatas_combo": int(args.top_candidatas),
            "umbral": float(clasificador.umbral),
            "instantes_evento_s": list(INSTANTES_EVENTO_S),
            "instante_norm_s": INSTANTE_NORM_S,
            "semilla": int(args.semilla),
        }
        rep_json = construir_reporte_json(cfg, perfiles, eval_res)
        rep_txt = formatear_reporte_texto(rep_json)
        rep_csv = formatear_csv(eval_res["resultados"])

        artefactos = {
            "contrafacticos.json": json.dumps(rep_json, ensure_ascii=False, indent=2).encode("utf-8"),
            "contrafacticos.txt": rep_txt.encode("utf-8"),
            "contrafacticos.csv": rep_csv.encode("utf-8"),
        }
        publicar(args.salida, {k: v for k, v in artefactos.items() if k in ARTEFACTOS})
    except (ErrorDatos, ErrorFuga, ValueError, FileNotFoundError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    except OSError as error:
        print(f"ERROR: no se pudo escribir en {args.salida}: {error}", file=sys.stderr)
        return 1

    print(rep_txt, end="")
    return 0
