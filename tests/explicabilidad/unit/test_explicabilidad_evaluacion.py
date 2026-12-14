"""Evaluación sobre las corridas de prueba: instantes, frecuencias, fidelidad, acuerdo y tiempos (015)."""
import numpy as np
import pytest

pytest.importorskip("torch")

from ayudas_explicabilidad import IDX, corrida_norm
from explicabilidad import atribucion
from explicabilidad.evaluacion import (
    evaluar_etapa1,
    evaluar_etapa2,
    fidelidad,
    instantes_prueba,
    resumen_sensores,
    tabla_acuerdo,
    tabla_fidelidad,
    tabla_tiempos,
)
from explicabilidad.juego import juego_etapa1


def _evento(rid, clase, inicio, semilla):
    """Corrida de evento con 300 filas: las 26 entradas con ruido y, en LOCA, P que baja desde el inicio."""
    corrida = corrida_norm(rid, semilla, nivel=0.0, clase=clase)
    generador = np.random.default_rng(semilla)
    corrida.serie = 0.2 * generador.standard_normal(corrida.serie.shape)
    if clase in ("LOCA", "LOCAC"):
        rampa = np.clip(np.arange(300) - inicio, 0, 30) * (-0.1)
        corrida.serie[:, IDX["P"]] += rampa
    return corrida


def _corridas():
    corridas = [corrida_norm("R61", 1, nivel=0.0), _evento("R63", "LOCA", 40, 3), _evento("R64", "LOCAC", 50, 4),
                _evento("R65", "ATWS", 60, 5)]
    inicios = {"R61": None, "R63": 40.0, "R64": 50.0, "R65": 60.0}
    return corridas, inicios


def _series2(corridas, inicios):
    series = {}
    for c in corridas:
        if c.clase in ("LOCA", "LOCAC"):
            generador = np.random.default_rng(int(c.id[1:]))
            s = 0.05 * generador.standard_normal((300, 2))
            if c.clase == "LOCA":
                s[:, 0] += np.clip(np.arange(300) - inicios[c.id], 0, 30) * 0.07
            series[c.id] = s
    return series


def test_instantes_de_prueba_son_mas_10_y_mas_30_del_inicio_y_60_en_norm():
    corridas = [corrida_norm("R61", 1), _evento("R63", "LOCA", 20, 3), _evento("R64", "LOCAC", 280, 4)]
    inicios = {"R61": None, "R63": 20.4, "R64": 280.0}
    pares = [(c.id, t) for c, t in instantes_prueba(corridas, inicios)]
    assert pares == [("R61", 60), ("R63", 31), ("R63", 51), ("R64", 290)]  # 310 queda fuera de las 300 filas


def test_evaluar_etapa1_explica_todos_los_diagnosticos_de_prueba(clf1, ref1):
    corridas, inicios = _corridas()
    r = evaluar_etapa1(clf1, corridas, inicios, ref1, semilla=42, usar_shap=False)
    principales = [x for x in r["registros"] if x["principal"]]
    claves = {(x["corrida"], x["instante_s"]) for x in principales}
    assert claves == {("R61", 60), ("R63", 50), ("R63", 70), ("R64", 60), ("R64", 80), ("R65", 70), ("R65", 90)}
    assert {x["metodo"] for x in r["registros"]} == {"oclusion"}
    assert all("caida_top" in x and "supera_azar" in x for x in principales)
    # solo un diagnóstico INCIERTO añade registros de la segunda clase (sin fidelidad propia)
    assert all(x["principal"] or x["diagnostico"] in ("INCIERTO", "UNCERTAIN") for x in r["registros"])
    assert r["acuerdos"] == [] and {t["metodo"] for t in r["tiempos"]} == {"oclusion"}
    assert {x["familia_real"] for x in r["registros"]} == {"NORM", "LOCA", "TRANS"}


def test_con_shap_se_calculan_los_dos_metodos_y_el_acuerdo(clf1, ref1):
    pytest.importorskip("shap")
    corridas, inicios = _corridas()
    r = evaluar_etapa1(clf1, corridas, inicios, ref1, semilla=42, usar_shap=True)
    assert {x["metodo"] for x in r["registros"]} == {"shap", "oclusion"}
    assert sum(1 for x in r["registros"] if x["principal"]) == 14 and len(r["acuerdos"]) == 7
    assert all(a["k"] == 3 for a in r["acuerdos"])
    assert {t["metodo"] for t in r["tiempos"]} == {"shap", "oclusion"}


def test_evaluar_etapa2_usa_solo_corridas_loca_y_locac_con_k_uno(clf2, ref2):
    corridas, inicios = _corridas()
    r = evaluar_etapa2(clf2, _series2(corridas, inicios), corridas, inicios, ref2, semilla=42, usar_shap=False)
    assert {x["corrida"] for x in r["registros"]} == {"R63", "R64"}
    assert {x["familia_real"] for x in r["registros"]} == {"LOCA", "LOCAC"}
    assert all(x["k"] == 1 and x["etapa"] == "etapa2" for x in r["registros"])


def test_la_frecuencia_cuenta_cada_diagnostico_una_vez_por_metodo(clf1, ref1):
    corridas, inicios = _corridas()
    r = evaluar_etapa1(clf1, corridas, inicios, ref1, semilla=42, usar_shap=False)
    filas = resumen_sensores(r["registros"])
    loca = [f for f in filas if f["familia_real"] == "LOCA"]
    assert loca
    # la familia LOCA reúne LOCA y LOCAC: 2 corridas × 2 instantes = 4 diagnósticos, contados una vez
    assert all(f["diagnosticos"] == 4 and f["veces_entre_primeros"] <= 4 for f in loca)
    assert all(f["frecuencia"] == pytest.approx(f["veces_entre_primeros"] / 4) for f in loca)
    assert sum(f["veces_entre_primeros"] for f in loca) <= 3 * 4
    assert all(f["veces_entre_primeros"] <= f["diagnosticos"] for f in filas)


def test_la_fidelidad_es_reproducible_y_distingue_un_buen_ranking_del_peor(clf1, ref1):
    serie = np.random.default_rng(0).normal(scale=0.2, size=(40, 26))
    serie[-30:, IDX["P"]] += np.linspace(0, -3, 30)
    juego = juego_etapa1(clf1, serie, ref1, clase="LOCA")
    buenos = atribucion.aportes_oclusion(juego)
    a = fidelidad(juego, buenos, 3, semilla=11)
    assert a == fidelidad(juego, buenos, 3, semilla=11)
    assert a["supera_azar"] is True and a["caida_top"] > a["caida_azar"]
    peor = fidelidad(juego, -buenos, 3, semilla=11)
    assert peor["supera_azar"] is False and peor["caida_top"] < peor["caida_azar"]


def test_los_sorteos_de_azar_no_dependen_del_generador_global(clf1, ref1):
    serie = np.random.default_rng(1).normal(scale=0.2, size=(40, 26))
    juego = juego_etapa1(clf1, serie, ref1, clase="NORM")
    aportes = atribucion.aportes_oclusion(juego)
    np.random.seed(0)
    a = fidelidad(juego, aportes, 3, semilla=5)
    np.random.seed(12345)
    atribucion.ordenar(aportes)
    b = fidelidad(juego, aportes, 3, semilla=5)
    assert a == b


def test_tablas_de_fidelidad_acuerdo_y_tiempos():
    registros = [
        {"etapa": "etapa1", "metodo": "shap", "familia_real": "LOCA", "principal": True, "caida_top": 0.8, "caida_azar": 0.1, "supera_azar": True},
        {"etapa": "etapa1", "metodo": "shap", "familia_real": "LOCA", "principal": True, "caida_top": 0.0, "caida_azar": 0.2, "supera_azar": False},
    ]
    fila = tabla_fidelidad(registros)[0]
    assert fila["diagnosticos"] == 2 and fila["fraccion_supera_azar"] == pytest.approx(0.5)
    assert fila["caida_media_top"] == pytest.approx(0.4) and fila["caida_media_azar"] == pytest.approx(0.15)
    acuerdos = [{"etapa": "etapa1", "familia_real": "LOCA", "k": 3, "coincidencia": 2, "correlacion": 0.5},
                {"etapa": "etapa1", "familia_real": "LOCA", "k": 3, "coincidencia": 3, "correlacion": 0.9}]
    ac = tabla_acuerdo(acuerdos)[0]
    assert ac["coincidencia_media"] == pytest.approx(2.5) and ac["correlacion_media"] == pytest.approx(0.7)
    tiempos = [{"etapa": "etapa1", "metodo": "shap", "segundos": s} for s in (0.1, 0.2, 0.3, 0.4, 1.0)]
    t = tabla_tiempos(tiempos)[0]
    assert t["n"] == 5 and t["mediana_s"] == pytest.approx(0.3) and t["p95_s"] == pytest.approx(0.88)
