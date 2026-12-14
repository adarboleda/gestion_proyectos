"""Comando `mapeo-eop`: recomendación EOP y alertas térmicas sobre el conjunto de prueba (KAN-32)."""

import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np

from clasificador_etapa1.config import TAU_MIN_S
from clasificador_etapa1.prediccion import cargar as cargar_etapa1
from estimador_termico.prediccion import cargar as cargar_estimador
from mapeo_eop.config import AVISO, DNBR_LIMITE, PCT_LIMITE
from mapeo_eop.mapeo import alertas_termicas, procedimiento
from preparacion_pwr3l.lectura import cargar_corridas
from preparacion_pwr3l.salida import N_ENTRADAS

MODELOS_POR_DEFECTO = "modelos"
REGLA_POR_DEFECTO = "resultados_regla_atws"
SALIDA_POR_DEFECTO = "resultados_mapeo_eop"


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Mapeo EOP y alertas térmicas sobre el conjunto de prueba (KAN-32).")
    p.add_argument("--origen", required=True, help="carpeta PWR 3L (solo lectura)")
    p.add_argument("--modelos", default=MODELOS_POR_DEFECTO, help="carpeta con etapa1 y estimador_termico")
    p.add_argument("--regla", default=REGLA_POR_DEFECTO, help="carpeta con evaluacion.csv de la regla de ATWS (006)")
    p.add_argument("--salida", default=SALIDA_POR_DEFECTO, help="carpeta donde se escriben mapeo_eop.json y .txt")
    return p


def _leer_regla_prueba(ruta: Path) -> dict:
    """Decisión de la regla de ATWS y instante de demanda por corrida de prueba."""
    with open(ruta / "evaluacion.csv", encoding="utf-8", newline="") as f:
        filas = [r for r in csv.DictReader(f) if r["conjunto"] == "test"]
    return {
        r["id"]: {
            "clase": r["clase"],
            "posible_atws": r["recomendacion"] == "posible ATWS",
            "t_demanda": float(r["t_demanda"]) if r["t_demanda"] else None,
        }
        for r in filas
    }


def _formatear(resultado: dict) -> str:
    lineas = [
        "Mapeo EOP y alertas térmicas (KAN-32)",
        f"Umbrales propuestos (pendientes de validar): DNBR < {DNBR_LIMITE}, PCT > {PCT_LIMITE} °C",
        "",
        f"{'Corrida':10s}{'Clase':10s}{'Demanda s':>11s}{'1er EOP s':>11s}{'EOP final':>22s}{'Alertas':>9s}{'1ª alerta s':>13s}",
    ]
    for c in resultado["corridas"]:
        lineas.append(
            f"{c['id']:10s}{c['clase']:10s}"
            f"{_num(c['t_demanda']):>11s}{_num(c['primer_eop_s']):>11s}"
            f"{' '.join(c['eop_final']) or '-':>22s}"
            f"{c['alertas']['n_alertas']:>9d}{_num(c['alertas']['primera_alerta_s']):>13s}"
        )
    lineas += ["", AVISO]
    return "\n".join(lineas) + "\n"


def _num(valor) -> str:
    return "-" if valor is None else f"{valor:g}"


def main(argv=None) -> int:
    args = _parser().parse_args(argv)
    modelos = Path(args.modelos)
    for carpeta in ("etapa1", "estimador_termico"):
        if not (modelos / carpeta / "modelo.pt").is_file():
            print(f"ERROR: falta el modelo {carpeta} en {modelos}.", file=sys.stderr)
            return 1
    try:
        regla = _leer_regla_prueba(Path(args.regla))
        todas = {c.id: c for c in cargar_corridas(args.origen)}
        faltan = [i for i in regla if i not in todas]
        if faltan:
            raise ValueError(f"corridas de la regla que no están en el origen: {faltan}.")
        clas1 = cargar_etapa1(modelos / "etapa1")
        estimador = cargar_estimador(modelos / "estimador_termico")
    except Exception as exc:  # noqa: BLE001 — cualquier fallo de datos o modelos termina con código 1
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    corridas = []
    for id_corrida in regla:
        serie = todas[id_corrida].serie[:, :N_ENTRADAS].astype(np.float64)
        estimado = estimador.estimar(serie)
        t = np.arange(serie.shape[0], dtype=float)
        eops_por_instante = []
        for i in range(serie.shape[0]):
            if i < TAU_MIN_S - 1:
                eops_por_instante.append(None)
                continue
            familia = clas1.clasificar(serie[: i + 1])["recomendacion"]
            eops_por_instante.append(procedimiento(familia, atws=regla[id_corrida]["posible_atws"]))
        primero = next((i for i, e in enumerate(eops_por_instante) if e and e["procedimientos"]), None)
        r = regla[id_corrida]
        corridas.append({
            "id": id_corrida,
            "clase": r["clase"],
            "posible_atws": r["posible_atws"],
            "t_demanda": r["t_demanda"],
            "primer_eop_s": float(t[primero]) if primero is not None else None,
            "eop_final": eops_por_instante[-1]["procedimientos"] if eops_por_instante[-1] else [],
            "alertas": alertas_termicas(estimado["dnbr"], estimado["pct"], t, r["t_demanda"]),
        })

    resultado = {
        "aviso": AVISO,
        "umbrales": {"dnbr_limite": DNBR_LIMITE, "pct_limite_c": PCT_LIMITE,
                     "estado": "propuesta, pendiente de validar con la experta"},
        "corridas": corridas,
        "resumen": {
            "corridas": len(corridas),
            "con_alerta": sum(1 for c in corridas if c["alertas"]["n_alertas"] > 0),
            "sin_demanda_con_alerta": sum(1 for c in corridas if c["t_demanda"] is None and c["alertas"]["n_alertas"] > 0),
        },
    }
    salida = Path(args.salida)
    salida.mkdir(parents=True, exist_ok=True)
    (salida / "mapeo_eop.json").write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
    (salida / "mapeo_eop.txt").write_text(_formatear(resultado), encoding="utf-8")
    print(_formatear(resultado))
    return 0
