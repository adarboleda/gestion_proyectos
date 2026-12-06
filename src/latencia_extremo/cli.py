"""Comando `medir-latencia`: latencia extremo a extremo del ciclo PWR 3L sobre el conjunto de prueba."""

import argparse
import json
import sys
from pathlib import Path

import numpy as np

from clasificador_etapa1.prediccion import cargar as cargar_etapa1
from clasificador_etapa2.canales import canales_corrida
from clasificador_etapa2.muestras import es_rama
from clasificador_etapa2.prediccion import cargar as cargar_etapa2
from estimador_termico.prediccion import cargar as cargar_estimador
from latencia_extremo.config import AVISO, ETAPAS_CON_PEOR_CASO
from latencia_extremo.medicion import medir_corridas
from preparacion_pwr3l.lectura import cargar_corridas

MODELOS_POR_DEFECTO = "modelos"
DATOS_POR_DEFECTO = "data_processed_pwr3l"
SALIDA_POR_DEFECTO = "resultados_latencia"
MODELOS_REQUERIDOS = ("etapa1", "etapa2", "estimador_termico")


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Latencia extremo a extremo del ciclo PWR 3L (KAN-31).")
    p.add_argument("--origen", required=True, help="carpeta PWR 3L con las corridas crudas (solo lectura)")
    p.add_argument("--modelos", default=MODELOS_POR_DEFECTO, help="carpeta con etapa1, etapa2 y estimador_termico")
    p.add_argument("--datos", default=DATOS_POR_DEFECTO, help="carpeta con metadata.json y X_test.npy")
    p.add_argument("--salida", default=SALIDA_POR_DEFECTO, help="carpeta donde se escriben latencia.json y latencia.txt")
    return p


def _formatear(resultado: dict) -> str:
    lineas = [
        "Latencia extremo a extremo (KAN-31)",
        f"Instantes medidos: {resultado['instantes']}",
        f"Hardware: {resultado['hardware']['dispositivo']} · {resultado['hardware']['cpu_nombre']} "
        f"· {resultado['hardware']['nucleos_logicos']} núcleos lógicos",
        "",
        f"{'Etapa':30s}{'p50 ms':>10s}{'p95 ms':>10s}{'p99 ms':>10s}{'máx ms':>10s}",
    ]
    for etapa in ETAPAS_CON_PEOR_CASO + ("total",):
        r = resultado["etapas"][etapa] if etapa != "total" else resultado["total"]
        lineas.append(f"{etapa:30s}{r['p50_ms']:10.3f}{r['p95_ms']:10.3f}{r['p99_ms']:10.3f}{r['max_ms']:10.3f}")
    lineas += ["", AVISO]
    return "\n".join(lineas) + "\n"


def main(argv=None) -> int:
    args = _parser().parse_args(argv)
    modelos = Path(args.modelos)
    datos = Path(args.datos)
    faltan = [m for m in MODELOS_REQUERIDOS if not (modelos / m / "modelo.pt").is_file()]
    if faltan:
        print(f"ERROR: faltan los modelos {faltan} en {modelos}. Entrena primero cada etapa.", file=sys.stderr)
        return 1
    try:
        from estimador_termico.entrenamiento import detectar_hardware

        meta = json.loads((datos / "metadata.json").read_text(encoding="utf-8"))
        series = np.load(datos / "X_test.npy")
        ids_test = meta["corridas"]["test"]
        if len(ids_test) != series.shape[0]:
            raise ValueError(f"metadata lista {len(ids_test)} corridas de prueba y X_test tiene {series.shape[0]}.")
        corridas = {c.id: c for c in cargar_corridas(args.origen)}
        # La Etapa 2 solo trabaja con ramas (como en 009): se mide solo ese subconjunto de prueba.
        posiciones = [k for k, i in enumerate(ids_test) if es_rama(corridas[i])]
        if not posiciones:
            raise ValueError("ninguna corrida de prueba tiene canales PWR/PWNT para la Etapa 2.")
        series = series[posiciones]
        canales = np.stack([canales_corrida(args.origen, corridas[ids_test[k]]) for k in posiciones]).astype(np.float64)
        ids_test = [ids_test[k] for k in posiciones]
        clas1 = cargar_etapa1(modelos / "etapa1")
        clas2 = cargar_etapa2(modelos / "etapa2")
        estimador = cargar_estimador(modelos / "estimador_termico")
        resultado = medir_corridas(clas1, clas2, estimador, series.astype(np.float64), canales)
    except Exception as exc:  # noqa: BLE001 — cualquier fallo de datos o modelos termina con código 1
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    resultado.update({
        "aviso": AVISO,
        "hardware": detectar_hardware(dispositivo="cpu"),
        "datos": {"corridas_prueba": len(ids_test), "series": str(datos / "X_test.npy")},
    })
    salida = Path(args.salida)
    salida.mkdir(parents=True, exist_ok=True)
    (salida / "latencia.json").write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
    (salida / "latencia.txt").write_text(_formatear(resultado), encoding="utf-8")
    print(_formatear(resultado))
    return 0
