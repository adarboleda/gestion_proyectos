"""Componentes del asistente de la Fase 4: carga de modelos, reparto sin fuga y verificación (016).

No entrena ni modifica nada: lee los modelos guardados de las Etapas 1 y 2 y del estimador térmico,
reconstruye el reparto sin fuga de 004, comprueba que ninguna corrida de prueba figure en entrenamiento
o validación de ningún modelo y calibra la regla de ATWS solo con las corridas de entrenamiento.
"""
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np

from clasificador_etapa1.eventos import inicios_evento
from clasificador_etapa2.canales import canales_corrida
from estimador_termico.prediccion import cargar as cargar_estimador
from evaluacion_fase4.config import SEMILLA
from explicabilidad.cli import series_etapa2
from explicabilidad.referencia import Referencia, referencia_etapa1, referencia_etapa2
from preparacion_pwr3l.config import CONJUNTOS
from preparacion_pwr3l.descubrimiento import Corrida, ErrorDatos, clave_id
from preparacion_pwr3l.grupos import formar_grupos
from preparacion_pwr3l.lectura import cargar_corridas
from preparacion_pwr3l.particion import repartir
from preparacion_pwr3l.verificacion import ErrorFuga, verificar_reparto
from regla_atws.cli import construir_casos
from regla_atws.regla import Regla, Resultado, calibrar, evaluar
from tiempo_deteccion.atws import ResultadoATWS, evaluar_atws
from tiempo_deteccion.falla import InstanteFalla, instantes_falla
from tiempo_deteccion.reproduccion import ErrorModelo

__all__ = ["Componentes", "ErrorFuga", "ErrorModelo", "calibrar_regla", "cargar_componentes", "verificar_modelos"]

MODELOS = {
    "etapa1": "entrenar-etapa1",
    "etapa2": "entrenar-etapa2",
    "estimador_termico": "entrenar-estimador-termico",
}


@dataclass(eq=False)
class Componentes:
    """Todo lo que el asistente necesita sobre las corridas de prueba, ya verificado."""

    pruebas: List[Corrida]  # corridas del conjunto de prueba, en orden natural de id
    clasificador1: object  # clasificador_etapa1.prediccion.Clasificador
    clasificador2: object  # clasificador_etapa2.prediccion.Clasificador
    estimador: object  # estimador_termico.prediccion.EstimadorTermico (o algo con `estimar(serie)`)
    referencia1: Referencia
    referencia2: Referencia
    series2: Dict[str, np.ndarray]  # series crudas (300, 2) de PWR y PWNT de cada corrida de prueba
    fallas: Dict[str, InstanteFalla]  # instante de la falla de cada corrida de evento
    inicios: Dict[str, Optional[float]]  # inicio del evento de cada corrida (None en NORM)
    regla: Regla  # regla de ATWS calibrada solo con entrenamiento
    resultados_regla: Dict[str, Resultado]  # decisión completa de la regla en cada corrida de prueba
    atws: Dict[str, ResultadoATWS]  # la misma decisión en el formato de 008
    semilla: int = SEMILLA
    config1: Dict = field(default_factory=dict)
    config2: Dict = field(default_factory=dict)
    config_estimador: Dict = field(default_factory=dict)
    tiempos: List[Dict] = field(default_factory=list)  # {"etapa", "componente", "segundos"}


def _reparto(corridas: List[Corrida], semilla: int):
    """Reparto sin fuga de 004, verificado de forma independiente."""
    reparto = repartir(formar_grupos(corridas), semilla)
    verificar_reparto(corridas, reparto)
    return reparto


def calibrar_regla(casos_entrenamiento) -> Regla:
    """Calibra la regla de ATWS solo con casos de entrenamiento (`ValueError` si hay alguno ajeno)."""
    return calibrar(list(casos_entrenamiento))


def _ids(listas: Dict, conjunto: str) -> set:
    return set(listas.get(conjunto, []))


def verificar_modelos(corridas: List[Corrida], reparto, configuraciones: Dict[str, Dict]) -> None:
    """Comprueba los tres modelos guardados contra el reparto sin fuga.

    `configuraciones`: `modelo.json` de «etapa1», «etapa2» y «estimador_termico». Lanza `ErrorModelo` si un
    modelo no corresponde al reparto (hay que regenerarlo) y `ErrorFuga` si una corrida de prueba figura en
    entrenamiento o validación de cualquiera de ellos.
    """
    existentes = {c.id for c in corridas}
    for nombre, configuracion in configuraciones.items():
        listas = configuracion["corridas"]
        faltan = sorted({i for conjunto in CONJUNTOS for i in _ids(listas, conjunto)} - existentes)
        if faltan:
            raise ErrorModelo(
                f"ERROR: el modelo de {nombre} menciona corridas que no están en los datos actuales "
                f"({', '.join(faltan[:5])}{'…' if len(faltan) > 5 else ''}): el reparto cambió; "
                f"regenere el modelo con {MODELOS[nombre]}."
            )
    prueba = {c.id for c in reparto.corridas["test"]}
    violaciones = []
    for nombre, configuracion in configuraciones.items():
        for conjunto in ("train", "val"):
            for rid in sorted(prueba & _ids(configuracion["corridas"], conjunto), key=clave_id):
                violaciones.append(f"{nombre}: la corrida {rid} está en prueba y también en {conjunto}")
    previas = _ids(configuraciones["etapa1"]["corridas"], "train") | _ids(configuraciones["etapa1"]["corridas"], "val")
    for rid in sorted(_ids(configuraciones["etapa2"]["corridas"], "test") & previas, key=clave_id):
        violaciones.append(f"la corrida {rid} es de prueba en la Etapa 2 y de entrenamiento o validación en la Etapa 1")
    if violaciones:
        raise ErrorFuga(violaciones)
    for nombre in ("etapa1", "estimador_termico"):
        listas = configuraciones[nombre]["corridas"]
        for conjunto in CONJUNTOS:
            if _ids(listas, conjunto) != {c.id for c in reparto.corridas[conjunto]}:
                raise ErrorModelo(
                    f"ERROR: el modelo de {nombre} no corresponde al reparto actual (conjunto {conjunto}); "
                    f"regenere el modelo con {MODELOS[nombre]}: use la misma semilla y los mismos datos."
                )
    for conjunto in CONJUNTOS:
        ajenas = _ids(configuraciones["etapa2"]["corridas"], conjunto) - {c.id for c in reparto.corridas[conjunto]}
        if ajenas:
            raise ErrorModelo(
                f"ERROR: el modelo de etapa2 no corresponde al reparto actual (conjunto {conjunto}: "
                f"{', '.join(sorted(ajenas, key=clave_id))}); regenere el modelo con {MODELOS['etapa2']}."
            )


def _leer_configuraciones(modelos: Path) -> Dict[str, Dict]:
    """`modelo.json` de cada modelo; `ErrorModelo` si falta algún archivo, con el comando para obtenerlo."""
    configuraciones = {}
    for nombre, comando in MODELOS.items():
        carpeta = modelos / nombre
        for archivo in ("modelo.pt", "modelo.json"):
            if not (carpeta / archivo).is_file():
                raise ErrorModelo(
                    f"ERROR: falta el modelo de {nombre}: no existe {carpeta / archivo} (ejecute {comando} primero)."
                )
        configuraciones[nombre] = json.loads((carpeta / "modelo.json").read_text(encoding="utf-8"))
    return configuraciones


def _cargar_modelo(cargador, carpeta: Path, nombre: str):
    try:
        return cargador(carpeta)
    except (KeyError, RuntimeError, TypeError, ValueError) as error:
        raise ErrorModelo(f"ERROR: el modelo guardado de {nombre} en {carpeta} no es válido: {error}.") from error


def cargar_componentes(origen, modelos, semilla: int = SEMILLA) -> Componentes:
    """Carga y verifica todo; lanza `ErrorDatos`, `ErrorModelo` o `ErrorFuga` antes de calcular nada."""
    from clasificador_etapa1.prediccion import cargar as cargar_etapa1
    from clasificador_etapa2.prediccion import cargar as cargar_etapa2

    modelos = Path(modelos)
    corridas = cargar_corridas(origen)
    if not any(c.estado == "usable" for c in corridas):
        raise ErrorDatos(str(origen), "no hay corridas usables")
    reparto = _reparto(corridas, semilla)
    configuraciones = _leer_configuraciones(modelos)
    verificar_modelos(corridas, reparto, configuraciones)

    clasificador1 = _cargar_modelo(cargar_etapa1, modelos / "etapa1", "etapa1")
    clasificador2 = _cargar_modelo(cargar_etapa2, modelos / "etapa2", "etapa2")
    estimador = _cargar_modelo(cargar_estimador, modelos / "estimador_termico", "estimador_termico")
    config1, config2 = clasificador1.configuracion, clasificador2.configuracion

    referencia1 = referencia_etapa1(corridas, config1)
    # La Etapa 2 solo lista ramas; sus corridas NORM de entrenamiento son las de la Etapa 1 (mismo reparto).
    referencia2 = referencia_etapa2(corridas, dict(config2, corridas=config1["corridas"]),
                                    lambda c: canales_corrida(origen, c))

    pruebas = sorted(reparto.corridas["test"], key=lambda c: clave_id(c.id))
    fallas = instantes_falla(origen, pruebas)
    inicios = inicios_evento(origen, pruebas)
    casos = construir_casos(origen, semilla)
    regla, atws = evaluar_atws(casos, fallas)  # calibra solo con los casos de entrenamiento
    ids_prueba = {c.id for c in pruebas}
    resultados_regla = {c.corrida.id: evaluar(regla, c) for c in casos if c.corrida.id in ids_prueba}
    return Componentes(
        pruebas=pruebas, clasificador1=clasificador1, clasificador2=clasificador2, estimador=estimador,
        referencia1=referencia1, referencia2=referencia2, series2=series_etapa2(origen, pruebas),
        fallas=fallas, inicios=inicios, regla=regla, resultados_regla=resultados_regla,
        atws={i: r for i, r in atws.items() if i in ids_prueba}, semilla=semilla,
        config1=config1, config2=config2, config_estimador=configuraciones["estimador_termico"],
    )
