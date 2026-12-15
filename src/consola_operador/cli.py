"""Línea de órdenes `construir-consola`: genera la consola del operador bilingüe (017)."""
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
from clasificador_etapa2.canales import canales_corrida
from clasificador_etapa2.muestras import es_rama
from clasificador_etapa2.prediccion import cargar as cargar_etapa2
from consola_operador.config import (
    ARTEFACTOS,
    ETAPA1_POR_DEFECTO,
    ETAPA2_POR_DEFECTO,
    ESTIMADOR_POR_DEFECTO,
    MAX_VARIABLES_CONTRAFACTICO,
    REGLA_POR_DEFECTO,
    SALIDA_POR_DEFECTO,
    SEMILLA,
)
from consola_operador.datos import construir_datos_consola
from consola_operador.plantilla import renderizar_html
from estimador_termico.prediccion import cargar as cargar_estimador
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


def cargar_etapa2_opcional(ruta):
    p = Path(ruta)
    if (p / "modelo.pt").is_file() and (p / "modelo.json").is_file():
        return cargar_etapa2(p)
    return None


def _leer_regla_opcional(ruta: Path) -> Dict[str, Dict]:
    archivo = ruta / "evaluacion.csv"
    if not archivo.is_file():
        return {}
    with open(archivo, encoding="utf-8", newline="") as fh:
        return {
            r["id"]: {
                "posible_atws": r.get("recomendacion") == "posible ATWS",
                "t_demanda": float(r["t_demanda"]) if r.get("t_demanda") else None,
            }
            for r in csv.DictReader(fh)
        }


def _crear_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="construir-consola",
        description="Genera la consola consultiva del operador en español e inglés (KAN-35).",
    )
    parser.add_argument("--origen", default=ORIGEN_POR_DEFECTO, help="carpeta PWR 3L (solo lectura)")
    parser.add_argument("--etapa1", default=ETAPA1_POR_DEFECTO, help="carpeta del modelo Etapa 1")
    parser.add_argument("--etapa2", default=ETAPA2_POR_DEFECTO, help="carpeta opcional del modelo Etapa 2")
    parser.add_argument("--estimador", default=ESTIMADOR_POR_DEFECTO, help="carpeta del estimador térmico")
    parser.add_argument("--regla", default=REGLA_POR_DEFECTO, help="carpeta opcional con evaluacion.csv ATWS")
    parser.add_argument("--salida", default=SALIDA_POR_DEFECTO, help="carpeta de salida")
    parser.add_argument("--con-shap", action="store_true", help="intenta SHAP antes de usar respaldo por oclusión")
    parser.add_argument("--max-variables", type=int, default=MAX_VARIABLES_CONTRAFACTICO, help="k máximo en contrafácticos")
    parser.add_argument("--semilla", type=int, default=SEMILLA, help="semilla reproducible")
    return parser


def publicar(salida, artefactos: Dict[str, bytes]) -> None:
    """Escribe los artefactos de la consola de forma atómica."""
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
        print('ERROR: falta PyTorch: pip install -e ".[modelo]"', file=sys.stderr)
        return 3
    try:
        corridas = cargar_corridas(args.origen)
        inicios = inicios_evento(args.origen, corridas)
        etapa1 = cargar_etapa1(args.etapa1)
        estimador = cargar_estimador(args.estimador)
        etapa2 = cargar_etapa2_opcional(args.etapa2)
        regla = _leer_regla_opcional(Path(args.regla))

        canales_e2 = None
        if etapa2 is not None:
            ids_test = set(etapa1.configuracion["corridas"]["test"])
            canales_e2 = {
                c.id: canales_corrida(args.origen, c)
                for c in corridas
                if c.id in ids_test and es_rama(c)
            }

        datos = construir_datos_consola(
            corridas=corridas,
            inicios=inicios,
            etapa1=etapa1,
            estimador=estimador,
            etapa2=etapa2,
            canales_etapa2=canales_e2,
            regla_atws=regla,
            origen_datos=args.origen,
            usar_shap=bool(args.con_shap),
            max_variables_cf=int(args.max_variables),
            semilla=int(args.semilla),
        )
        html = renderizar_html(datos)
        json_bytes = json.dumps(datos, ensure_ascii=False, indent=2).encode("utf-8")
        publicar(
            args.salida,
            {
                "consola_operador.html": html.encode("utf-8"),
                "datos_consola.json": json_bytes,
            },
        )
    except (ErrorDatos, ErrorFuga, ValueError, FileNotFoundError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    except OSError as error:
        print(f"ERROR: no se pudo escribir en {args.salida}: {error}", file=sys.stderr)
        return 1

    print(
        f"Consola generada en {args.salida}: "
        f"{datos['meta']['total_corridas']} corridas de prueba, "
        f"HTML={len(html) / 1024:.1f} KB, metodo_xai={datos['meta']['metodo_explicabilidad']}."
    )
    return 0
