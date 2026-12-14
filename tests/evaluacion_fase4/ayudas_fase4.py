"""Corridas, modelos, regla y estimador sintéticos para las pruebas de la evaluación integrada (016).

Se reutilizan los clasificadores sintéticos de 015: en la Etapa 1 solo `P` distingue LOCA de NORM y solo
`WFWA` distingue TRANS (una rampa de −0,1 por segundo durante 30 s a partir del inicio del evento); en la
Etapa 2 solo el canal `PWR` distingue LOCA de LOCAC. Las cinco corridas de prueba tienen 300 filas y 33
variables:

    R61 NORM (sin evento) · R63 LOCA (inicio 40) · R64 LOCAC (inicio 50) · R66 TRIP_OK (inicio 60) ·
    R65 ATWS (inicio 70)

La señal de disparo de la regla de ATWS llega 2 s después del inicio (R66, R65) o 5 s después (R63, R64).
"""
import json
from types import SimpleNamespace

import numpy as np

from ayudas_explicabilidad import (
    IDX,
    clasificador_etapa1,
    clasificador_etapa2,
    configuracion_etapa1,
    configuracion_etapa2,
    guardar_modelos as guardar_modelos_015,
)
from preparacion_pwr3l.config import PASOS, VARIABLES
from preparacion_pwr3l.descubrimiento import Corrida
from regla_atws.eventos import Senal
from regla_atws.regla import Caso, evaluar
from tiempo_deteccion.falla import InstanteFalla

COL_DNBR = VARIABLES.index("DNBR")
COL_TPCT = VARIABLES.index("TPCT")
INDICE_PWNT = VARIABLES.index("PWNT")

INICIOS = {"R61": None, "R63": 40.0, "R64": 50.0, "R66": 60.0, "R65": 70.0}
CLASES = {"R61": "NORM", "R63": "LOCA", "R64": "LOCAC", "R66": "TRIP_OK", "R65": "ATWS"}
SENALES = {"R63": 45.0, "R64": 55.0, "R66": 62.0, "R65": 72.0}  # segundo de la señal de disparo
LISTAS = {
    "train": ["R31", "R32", "R41", "R42"], "val": ["R34"], "test": ["R61", "R63", "R64", "R65", "R66"],
}
LISTAS_ETAPA2 = {"train": [], "val": [], "test": ["R63", "R64"]}


def _corrida(rid, clase, semilla, inicio, variable):
    corrida = Corrida(rid, clase, "auto", f"auto/{rid}_{clase}/plotdata.csv", estado="usable")
    corrida.filas = PASOS
    corrida.paso_segundos = 1
    serie = 0.2 * np.random.default_rng(semilla).standard_normal((PASOS, len(VARIABLES)))
    serie[:, COL_DNBR] = 2.0
    serie[:, COL_TPCT] = 400.0
    if inicio is not None:
        serie[:, IDX[variable]] += -0.1 * np.clip(np.arange(PASOS) - inicio, 0, 30)
    corrida.serie = serie
    return corrida


def corridas_prueba():
    """Las cinco corridas de prueba: NORM, LOCA, LOCAC, ATWS y TRIP_OK (en el orden de `LISTAS['test']`)."""
    variable = {"LOCA": "P", "LOCAC": "P", "TRIP_OK": "WFWA", "ATWS": "WFWA"}
    corridas = [
        _corrida(rid, CLASES[rid], int(rid[1:]), INICIOS[rid], variable.get(CLASES[rid]))
        for rid in ("R61", "R63", "R64", "R65", "R66")
    ]
    return corridas


def corridas_de_entrenamiento():
    """Corridas de entrenamiento y validación: dos NORM, un ATWS, un TRIP_OK y una NORM de validación."""
    return [
        _corrida("R31", "NORM", 31, None, None), _corrida("R32", "NORM", 32, None, None),
        _corrida("R41", "ATWS", 41, 70.0, "WFWA"), _corrida("R42", "TRIP_OK", 42, 60.0, "WFWA"),
        _corrida("R34", "NORM", 34, None, None),
    ]


def todas_las_corridas():
    return corridas_de_entrenamiento() + corridas_prueba()


def reparto_sintetico(corridas):
    """Objeto con `.corridas` por conjunto, según `LISTAS` (sustituye al reparto sin fuga de 004)."""
    por_id = {c.id: c for c in corridas}
    return SimpleNamespace(corridas={k: [por_id[i] for i in ids] for k, ids in LISTAS.items()})


def _pwnt(scram=None, fin=100.0):
    pwnt = np.full(PASOS, 100.0)
    if scram is not None:
        pwnt[int(np.ceil(scram)):] = fin
    return pwnt


def casos_regla(corridas, conjuntos):
    """Casos de la regla de ATWS: la señal llega y, salvo en el ATWS, el scram baja el flujo a 5 %."""
    casos = []
    for corrida in corridas:
        conjunto = next((k for k, ids in conjuntos.items() if corrida.id in ids), None)
        if conjunto is None:
            continue
        senal = SENALES.get(corrida.id)
        if corrida.id in ("R41",):
            senal = 72.0
        elif corrida.id == "R42":
            senal = 62.0
        if senal is None:
            casos.append(Caso(corrida, conjunto, None, None, _pwnt()))
            continue
        es_atws = corrida.clase == "ATWS"
        casos.append(Caso(
            corrida, conjunto, Senal(senal, "turbine trip", "registro"), senal + 1.0,
            _pwnt(None if es_atws else senal + 1.0, 5.0),
        ))
    return casos


def fallas_sinteticas():
    return {
        rid: InstanteFalla(inicio, "programado", f"carpeta _t{int(inicio)}", inicio, False, None)
        for rid, inicio in INICIOS.items() if inicio is not None
    }


def series_etapa2(corridas):
    """Series crudas (300, 2) de PWR y PWNT; la potencia sube después del inicio solo en LOCA."""
    series = {}
    for c in corridas:
        s = 0.05 * np.random.default_rng(int(c.id[1:])).standard_normal((PASOS, 2))
        if c.clase == "LOCA":
            s[:, 0] += np.clip(np.arange(PASOS) - INICIOS[c.id], 0, 30) * 0.07
        series[c.id] = s
    return series


class EstimadorFalso:
    """Estimador térmico por duck typing: devuelve las curvas configuradas de cada corrida.

    La corrida se reconoce por el primer valor de su serie (ruido único). Sin configuración, las curvas son
    constantes (DNBR 2,0 y PCT 400 °C), que no disparan ninguna alerta.
    """

    def __init__(self, corridas, curvas=None):
        self._claves = {round(float(c.serie[0, 0]), 9): c.id for c in corridas}
        self.curvas = curvas or {}
        self.llamadas = []

    def estimar(self, serie):
        self.llamadas.append(len(serie))
        rid = self._claves[round(float(serie[0, 0]), 9)]
        dnbr, pct = self.curvas.get(rid, (np.full(len(serie), 2.0), np.full(len(serie), 400.0)))
        return {"dnbr": np.asarray(dnbr, dtype=np.float64)[: len(serie)],
                "pct": np.asarray(pct, dtype=np.float64)[: len(serie)]}


class EstimadorCausal:
    """Estimador que depende solo del pasado: DNBR baja con el máximo acumulado de la caída de `P`."""

    def estimar(self, serie):
        caida = np.maximum.accumulate(np.maximum(-np.asarray(serie)[:, IDX["P"]], 0.0))
        return {"dnbr": 2.0 - 0.1 * caida, "pct": 400.0 + 300.0 * caida}


class ModeloQueFalla:
    """Sustituto de un clasificador cuya llamada se prohíbe (comprueba que no se ejecuta)."""

    umbral = 0.8

    def clasificar(self, *args, **kwargs):
        raise AssertionError("la Etapa 2 no debe ejecutarse")


def clasificador_constante(probabilidades):
    """Clasificador de Etapa 1 que da siempre las mismas probabilidades (NORM, LOCA, TRANS)."""
    import torch

    logaritmos = torch.log(torch.tensor(probabilidades, dtype=torch.float32))

    class _Constante(torch.nn.Module):
        def forward(self, x):
            return logaritmos.expand(len(x), -1)

    return SimpleNamespace(
        modelo=_Constante(), media=np.zeros(26), escala=np.ones(26), umbral=0.8,
        configuracion=configuracion_etapa1(LISTAS), familias=["NORM", "LOCA", "TRANS"],
    )


class Etapa2Incierta:
    """Etapa 2 que siempre se abstiene (UNCERTAIN) cuando se le consulta con la familia LOCA."""

    umbral = 0.8

    def clasificar(self, serie, familia_etapa1="LOCA"):
        if familia_etapa1 != "LOCA":
            return {"probabilidades": None, "recomendacion": "NO_APLICA"}
        return {"probabilidades": {"LOCA": 0.55, "LOCAC": 0.45}, "recomendacion": "UNCERTAIN"}


class Etapa2Fija:
    """Etapa 2 que siempre decide la rama indicada con probabilidad 0,9 cuando la familia es LOCA."""

    umbral = 0.8

    def __init__(self, rama):
        self.rama = rama

    def clasificar(self, serie, familia_etapa1="LOCA"):
        if familia_etapa1 != "LOCA":
            return {"probabilidades": None, "recomendacion": "NO_APLICA"}
        otra = "LOCAC" if self.rama == "LOCA" else "LOCA"
        return {"probabilidades": {self.rama: 0.9, otra: 0.1}, "recomendacion": self.rama}


def componentes_sinteticos(curvas=None, estimador=None, clasificador1=None, clasificador2=None, corridas=None):
    """`Componentes` armado a mano: clasificadores de 015, regla calibrada solo con entrenamiento."""
    from evaluacion_fase4.componentes import Componentes
    from explicabilidad.referencia import Referencia
    from preparacion_pwr3l.config import VARIABLES_ENTRADA
    from regla_atws.regla import calibrar
    from tiempo_deteccion.atws import evaluar_atws

    todas = todas_las_corridas()
    pruebas = corridas if corridas is not None else [c for c in todas if c.id in LISTAS["test"]]
    casos = casos_regla(todas, LISTAS)
    fallas = fallas_sinteticas()
    regla, atws = evaluar_atws(casos, fallas)
    assert regla.umbral == calibrar([c for c in casos if c.conjunto == "train"]).umbral
    return Componentes(
        pruebas=pruebas,
        clasificador1=clasificador1 or clasificador_etapa1(),
        clasificador2=clasificador2 or clasificador_etapa2(),
        estimador=estimador or EstimadorFalso(pruebas, curvas),
        referencia1=Referencia("etapa1", tuple(VARIABLES_ENTRADA), np.zeros(26), np.zeros(26), []),
        referencia2=Referencia("etapa2", ("PWR", "PWNT"), np.zeros(2), np.zeros(2), []),
        series2=series_etapa2(pruebas),
        fallas=fallas,
        inicios=dict(INICIOS),
        regla=regla,
        resultados_regla={c.corrida.id: evaluar(regla, c) for c in casos if c.conjunto == "test"},
        atws=atws,
        semilla=42,
        config1=configuracion_etapa1(LISTAS),
        config2=configuracion_etapa2(LISTAS_ETAPA2),
        config_estimador={"corridas": LISTAS},
    )


def guardar_modelos(raiz, listas=None, listas_etapa2=None, listas_estimador=None):
    """Escribe `modelo.pt` y `modelo.json` de las tres etapas en `raiz/etapa1`, `etapa2` y `estimador_termico`."""
    listas = listas or LISTAS
    e1, e2 = guardar_modelos_015(raiz, listas)
    configuracion = json.loads((e2 / "modelo.json").read_text(encoding="utf-8"))
    configuracion["corridas"] = listas_etapa2 or LISTAS_ETAPA2
    (e2 / "modelo.json").write_text(json.dumps(configuracion), encoding="utf-8")
    estimador = raiz / "estimador_termico"
    estimador.mkdir(parents=True)
    (estimador / "modelo.pt").write_bytes(b"sintetico")
    (estimador / "modelo.json").write_text(json.dumps({"corridas": listas_estimador or listas}), encoding="utf-8")
    return e1, e2, estimador


def parchear_entorno(monkeypatch, curvas=None):
    """Sustituye la lectura de datos de `componentes` por las corridas sintéticas; devuelve un diccionario."""
    from evaluacion_fase4 import componentes as modulo

    todas = todas_las_corridas()
    pruebas = [c for c in todas if c.id in LISTAS["test"]]
    casos = casos_regla(todas, LISTAS)
    estimador = EstimadorFalso(pruebas, curvas)
    monkeypatch.setattr(modulo, "cargar_corridas", lambda origen: todas)
    monkeypatch.setattr(modulo, "_reparto", lambda corridas, semilla: reparto_sintetico(corridas))
    monkeypatch.setattr(modulo, "instantes_falla", lambda origen, corridas: fallas_sinteticas())
    monkeypatch.setattr(modulo, "inicios_evento", lambda origen, corridas: dict(INICIOS))
    monkeypatch.setattr(modulo, "construir_casos", lambda origen, semilla: casos)
    monkeypatch.setattr(modulo, "series_etapa2", lambda origen, corridas: series_etapa2(corridas))
    monkeypatch.setattr(modulo, "canales_corrida", lambda origen, corrida: np.zeros((PASOS, 2)))
    monkeypatch.setattr(modulo, "cargar_estimador", lambda ruta: estimador)
    return {"todas": todas, "pruebas": pruebas, "estimador": estimador}
