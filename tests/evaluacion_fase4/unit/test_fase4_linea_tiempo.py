"""Línea de tiempo con la recomendación integrada, segundo a segundo y de forma causal (016, US1)."""
import dataclasses

import numpy as np
import pytest

pytest.importorskip("torch")

from ayudas_fase4 import (
    Etapa2Incierta,
    EstimadorCausal,
    ModeloQueFalla,
    clasificador_constante,
    componentes_sinteticos,
)
from evaluacion_fase4.config import COLUMNAS_LINEA
from evaluacion_fase4.linea_tiempo import armar_linea_tiempo, diagnostico_en, estado_atws
from tiempo_deteccion.falla import InstanteFalla

NORM, LOCA, TRANS = [0.9, 0.05, 0.05], [0.05, 0.9, 0.05], [0.05, 0.05, 0.9]
INCIERTO = [0.5, 0.3, 0.2]


def _filas(filas, corrida):
    return sorted((f for f in filas if f["corrida"] == corrida), key=lambda f: f["segundo"])


def _con_constante(probabilidades, **kwargs):
    return armar_linea_tiempo(componentes_sinteticos(clasificador1=clasificador_constante(probabilidades), **kwargs))


def test_hay_una_fila_por_corrida_de_prueba_y_segundo(linea_base, componentes_base):
    assert len(linea_base) == len(componentes_base.pruebas) * 300
    for corrida in componentes_base.pruebas:
        assert [f["segundo"] for f in _filas(linea_base, corrida.id)] == list(range(300))
    assert all(list(f) == list(COLUMNAS_LINEA) for f in linea_base)


def test_los_primeros_segundos_no_tienen_diagnostico_y_no_se_inventa_uno(linea_base):
    for fila in (f for f in linea_base if f["segundo"] < 5):
        assert fila["diagnostico"] == "SIN_DIAGNOSTICO"
        assert fila["procedimiento"] == "ninguno"
        assert fila["p_NORM"] is None and fila["p_LOCA"] is None and fila["p_TRANS"] is None
        assert fila["rama"] is None and fila["resultado_procedimiento"] is None
    assert all(f["diagnostico"] != "SIN_DIAGNOSTICO" for f in linea_base if f["segundo"] >= 5)


def test_con_familia_distinta_de_loca_la_rama_no_aplica_y_la_etapa2_no_se_ejecuta(componentes_base):
    sin_loca = [c for c in componentes_base.pruebas if c.clase in ("NORM", "ATWS", "TRIP_OK")]
    filas = armar_linea_tiempo(componentes_sinteticos(clasificador2=ModeloQueFalla(), corridas=sin_loca))
    assert all(f["rama"] == "NO_APLICA" for f in filas if f["segundo"] >= 5)
    assert all(f["p_rama_LOCA"] is None for f in filas)


def test_con_loca_la_etapa2_decide_la_rama(linea_base):
    filas = [f for f in _filas(linea_base, "R63") if f["diagnostico"] == "LOCA"]
    assert filas and all(f["rama"] in ("LOCA", "LOCAC", "UNCERTAIN") for f in filas)
    assert all(f["p_rama_LOCA"] is not None and f["p_rama_LOCAC"] is not None for f in filas)


def test_si_la_etapa2_se_abstiene_lo_declara_y_no_confirma_ninguna_rama():
    filas = _con_constante(LOCA, clasificador2=Etapa2Incierta())
    loca = [f for f in _filas(filas, "R63") if f["segundo"] >= 5]
    assert all(f["rama"] == "UNCERTAIN" for f in loca)
    assert all(f["rama"] not in ("LOCA", "LOCAC") for f in loca)
    assert all(f["procedimiento"] == "E-1+ES-1.2" for f in loca)


def test_con_diagnostico_incierto_no_hay_procedimiento_y_se_marca_revision_humana():
    filas = _con_constante(INCIERTO)
    for fila in (f for f in filas if f["segundo"] >= 5):
        assert fila["diagnostico"] == "INCIERTO" and fila["procedimiento"] == "ninguno"
        assert fila["revision_humana"] is True and fila["rama"] == "NO_APLICA"
    assert all(f["revision_humana"] is False for f in filas if f["segundo"] < 5)


def test_estado_atws_pasa_de_sin_demanda_a_en_espera_y_a_la_decision(componentes_base):
    resultado = componentes_base.resultados_regla["R65"]  # señal 72, demanda 73, decisión 75
    assert (resultado.t_senal, resultado.t_demanda, resultado.t_decision) == (72.0, 73.0, 75)
    estados = [estado_atws(resultado, t) for t in (0, 71, 72, 74, 75, 299)]
    assert estados == ["sin demanda", "sin demanda", "en espera", "en espera", "posible ATWS", "posible ATWS"]
    assert estado_atws(componentes_base.resultados_regla["R66"], 299) == "sin ATWS"
    assert estado_atws(componentes_base.resultados_regla["R61"], 299) == "sin demanda"
    assert estado_atws(None, 10) == "sin demanda"


def test_fr_s1_solo_aparece_desde_el_segundo_en_que_la_regla_decide():
    filas = _con_constante(TRANS)
    atws = _filas(filas, "R65")
    assert [f["decision_atws"] for f in atws if f["segundo"] in (71, 74, 75)] == ["sin demanda", "en espera", "posible ATWS"]
    assert all("FR-S.1" not in f["procedimiento"] for f in atws if f["segundo"] < 75)
    assert all(f["procedimiento"] == "FR-S.1" for f in atws if f["segundo"] >= 75)
    assert all(f["procedimiento"] == "E-0" for f in atws if 5 <= f["segundo"] < 75)
    assert all(f["procedimiento"] == "E-0" for f in _filas(filas, "R66") if f["segundo"] >= 5)


def test_regla_con_posible_atws_y_diagnostico_distinto_de_trans_es_un_conflicto_y_sigue_la_tabla_fija():
    filas = _con_constante(NORM)
    atws = _filas(filas, "R65")
    decididos = [f for f in atws if f["segundo"] >= 75]
    assert decididos and all(f["conflicto_atws"] is True for f in decididos)
    assert all(f["procedimiento"] == "ninguno" for f in decididos)
    assert not any(f["conflicto_atws"] for f in atws if f["segundo"] < 75)
    assert not any(f["conflicto_atws"] for f in _filas(filas, "R66"))
    assert not any(f["conflicto_atws"] for f in _filas(_con_constante(TRANS), "R65"))


def _filas_con_alertas():
    base = np.full(300, 2.0), np.full(300, 400.0)
    dnbr, pct = base[0].copy(), base[1].copy()
    dnbr[60:64] = 1.0  # antes de la demanda (73): no debe alertar
    dnbr[80:100] = 1.0
    pct[90:120] = 1300.0
    componentes = componentes_sinteticos(curvas={"R65": (dnbr, pct), "R61": (np.full(300, 1.0), np.full(300, 1300.0))})
    real = componentes.pruebas[3]  # R65
    real.serie[:, 26] = 2.0
    real.serie[82:100, 26] = 1.0
    real.serie[90:120, 27] = 1300.0
    return armar_linea_tiempo(componentes)


def test_las_alertas_solo_aparecen_desde_la_demanda_y_se_acumulan_hasta_el_segundo_evaluado():
    filas = _filas(_filas_con_alertas(), "R65")
    por_segundo = {f["segundo"]: f for f in filas}
    assert all(f["alerta_est"] in (None, "") for f in filas if f["segundo"] < 73)
    assert por_segundo[79]["alerta_est"] in (None, "") and por_segundo[79]["alertas_acumuladas"] == 0
    assert por_segundo[80]["alerta_est"] == "DNBR" and por_segundo[80]["alertas_acumuladas"] == 1
    assert por_segundo[81]["alertas_acumuladas"] == 2
    assert por_segundo[90]["alerta_est"] == "DNBR+PCT" and por_segundo[90]["alertas_acumuladas"] == 12
    assert por_segundo[299]["alertas_acumuladas"] == 20 + 30
    assert por_segundo[80]["alerta_real"] in (None, "") and por_segundo[82]["alerta_real"] == "DNBR"


def test_sin_demanda_no_hay_alertas_aunque_las_curvas_crucen_los_limites():
    filas = _filas(_filas_con_alertas(), "R61")
    assert all(f["alerta_est"] in (None, "") and f["alerta_real"] in (None, "") for f in filas)
    assert all(f["alertas_acumuladas"] == 0 for f in filas)
    assert filas[100]["dnbr_est"] == 1.0  # la curva se registra aunque no haya demanda


def test_la_fila_de_t_no_cambia_al_alterar_los_datos_posteriores():
    base = componentes_sinteticos(estimador=EstimadorCausal())
    alterados = [dataclasses.replace(c, serie=c.serie.copy()) for c in base.pruebas]
    for c in alterados:
        c.serie[101:, :] = np.random.default_rng(1).normal(5.0, 3.0, c.serie[101:, :].shape)
    series2 = {i: s.copy() for i, s in base.series2.items()}
    for s in series2.values():
        s[101:, :] = 7.0
    nuevo = dataclasses.replace(base, pruebas=alterados, series2=series2, estimador=EstimadorCausal())
    original, alterado = armar_linea_tiempo(base), armar_linea_tiempo(nuevo)
    comparables = [(a, b) for a, b in zip(original, alterado) if a["segundo"] <= 100]
    assert len(comparables) == 5 * 101
    for a, b in comparables:
        for campo in COLUMNAS_LINEA:
            if isinstance(a[campo], float):
                assert a[campo] == pytest.approx(b[campo], abs=1e-6), (a["corrida"], a["segundo"], campo)
            else:
                assert a[campo] == b[campo], (a["corrida"], a["segundo"], campo)
    assert any(a["p_LOCA"] != pytest.approx(b["p_LOCA"], abs=1e-6)
               for a, b in zip(original, alterado) if a["segundo"] > 110 and a["p_LOCA"] is not None)


def test_familia_real_y_procedimiento_esperado_cambian_en_la_falla(linea_base):
    loca = {f["segundo"]: f for f in _filas(linea_base, "R63")}
    assert (loca[39]["fase"], loca[39]["familia_real_t"], loca[39]["procedimiento_esperado"]) == ("antes_falla", "NORM", "ninguno")
    assert (loca[40]["fase"], loca[40]["familia_real_t"], loca[40]["procedimiento_esperado"]) == ("desde_falla", "LOCA", "E-1+ES-1.2")
    atws = {f["segundo"]: f for f in _filas(linea_base, "R65")}
    assert (atws[70]["familia_real_t"], atws[70]["procedimiento_esperado"]) == ("TRANS", "FR-S.1")
    assert _filas(linea_base, "R66")[200]["procedimiento_esperado"] == "E-0"
    norm = _filas(linea_base, "R61")
    assert all(f["fase"] == "sin_falla" and f["familia_real_t"] == "NORM" and f["procedimiento_esperado"] == "ninguno" for f in norm)
    assert loca[50]["desde_inicio_s"] == 10 and norm[50]["desde_inicio_s"] is None
    assert loca[0]["aviso"] and loca[1]["aviso"] == ""


def test_resultado_del_procedimiento_coincide_ninguno_o_distinto():
    trans = {f["segundo"]: f for f in _filas(_con_constante(TRANS), "R66")}
    assert trans[4]["resultado_procedimiento"] is None
    assert trans[30]["resultado_procedimiento"] == "distinto"  # E-0 antes de la falla (60): falsa alarma
    assert trans[100]["resultado_procedimiento"] == "coincide"
    assert {f["resultado_procedimiento"] for f in _filas(_con_constante(NORM), "R66") if f["segundo"] >= 60} == {"ninguno"}
    assert {f["resultado_procedimiento"] for f in _filas(_con_constante(LOCA), "R66") if f["segundo"] >= 60} == {"distinto"}
    incierto = _filas(_con_constante(INCIERTO), "R61")
    assert {f["resultado_procedimiento"] for f in incierto if f["segundo"] >= 5} == {"ninguno"}
    assert {f["resultado_procedimiento"] for f in _filas(_con_constante(NORM), "R61") if f["segundo"] >= 5} == {"coincide"}


def test_una_corrida_con_falla_incierta_queda_sin_referencia(componentes_base):
    fallas = dict(componentes_base.fallas)
    fallas["R63"] = InstanteFalla(40.0, "programado", "carpeta _t40", 10.0, True, "el validador ve cambios antes")
    filas = _filas(armar_linea_tiempo(dataclasses.replace(componentes_base, fallas=fallas)), "R63")
    assert {f["fase"] for f in filas} == {"sin_referencia"}
    assert all(f["familia_real_t"] is None and f["procedimiento_esperado"] is None
               and f["resultado_procedimiento"] is None for f in filas)
    assert all(f["diagnostico"] != "SIN_DIAGNOSTICO" for f in filas if f["segundo"] >= 5)


def test_diagnostico_en_usa_el_umbral_o_se_abstiene():
    assert diagnostico_en(np.array([0.1, 0.8, 0.1]), 0.8) == "LOCA"
    assert diagnostico_en(np.array([0.1, 0.79, 0.11]), 0.8) == "INCIERTO"


def test_se_registran_los_tiempos_de_cada_componente(componentes_base, linea_base):
    componentes = {t["componente"] for t in componentes_base.tiempos}
    assert {"etapa1", "etapa2", "estimador_termico", "regla_atws"} <= componentes
    assert all(t["segundos"] >= 0 for t in componentes_base.tiempos)
