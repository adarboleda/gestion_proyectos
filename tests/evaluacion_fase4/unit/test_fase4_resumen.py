"""Resumen frente a la clase real, metas heredadas de 008 y 009 y contraste de alertas, también lo desfavorable (016, US3)."""
import dataclasses

import numpy as np
import pytest

pytest.importorskip("torch")

from ayudas_fase4 import Etapa2Fija, clasificador_constante, componentes_sinteticos
from evaluacion_fase4.linea_tiempo import armar_linea_tiempo, lineas_de_filas
from evaluacion_fase4.resumen import resumir
from tiempo_deteccion import evaluacion as evaluacion_008
from tiempo_deteccion.falla import InstanteFalla

NORM, LOCA, TRANS = [0.9, 0.05, 0.05], [0.05, 0.9, 0.05], [0.05, 0.05, 0.9]
SIN_EXPLICACIONES = {"registros": [], "esperados": 0, "omitidos": 0, "por_metodo": {"shap": 0, "oclusion": 0},
                     "usar_shap": False}


def _resumen(c, explicaciones=None):
    filas = armar_linea_tiempo(c)
    return resumir(c, filas, explicaciones or SIN_EXPLICACIONES), filas


@pytest.fixture(scope="module")
def base(componentes_base):
    return _resumen(componentes_base)


def _grupos(resumen):
    return {(g["familia_real"], g["fase"]): g for g in resumen["indicadores"]}


def test_en_cada_grupo_los_tres_indicadores_suman_los_segundos_con_diagnostico(base):
    resumen, filas = base
    assert resumen["indicadores"]
    for g in resumen["indicadores"]:
        assert g["correcto"] + g["abstencion"] + g["error_confianza_alta"] == g["segundos"]
        assert g["proc_coincide"] + g["proc_ninguno"] + g["proc_distinto"] == g["segundos"]
    assert sum(g["segundos"] for g in resumen["indicadores"]) == sum(
        1 for f in filas if f["segundo"] >= 5 and f["fase"] != "sin_referencia")


def test_los_primeros_segundos_se_informan_aparte(base, componentes_base):
    resumen, _ = base
    assert sum(g["sin_diagnostico"] for g in resumen["indicadores"]) == 5 * len(componentes_base.pruebas)
    assert _grupos(resumen)[("NORM", "sin_falla")]["sin_diagnostico"] == 5


def test_las_corridas_con_falla_incierta_se_informan_aparte_y_no_entran_en_antes_ni_despues(componentes_base):
    fallas = dict(componentes_base.fallas)
    fallas["R63"] = InstanteFalla(40.0, "programado", "carpeta _t40", 10.0, True, "el validador ve cambios antes")
    resumen, filas = _resumen(dataclasses.replace(componentes_base, fallas=fallas))
    assert resumen["sin_referencia"] == {"corridas": ["R63"], "segundos": 295}
    grupos = _grupos(resumen)
    assert grupos[("LOCA", "antes_falla")]["corridas"] == 1 and grupos[("LOCA", "desde_falla")]["corridas"] == 1
    assert sum(g["segundos"] for g in resumen["indicadores"]) == 4 * 295


def test_las_metas_de_diagnostico_y_de_atws_coinciden_con_las_funciones_de_008(base, componentes_base):
    resumen, filas = base
    resultados = evaluacion_008.resultados_por_corrida(
        [(c, "test") for c in componentes_base.pruebas], lineas_de_filas(filas), componentes_base.fallas,
        componentes_base.atws)
    esperadas = evaluacion_008.metas(resultados)
    diagnostico, atws = resumen["metas"]["diagnostico_10s"], resumen["metas"]["atws_3s"]
    assert (diagnostico["numerador"], diagnostico["denominador"]) == (
        esperadas["diagnostico_10s"]["dentro"], esperadas["diagnostico_10s"]["total"])
    assert (atws["numerador"], atws["denominador"]) == (
        esperadas["atws_3s"]["solo_prueba"]["dentro"], esperadas["atws_3s"]["solo_prueba"]["total"])
    assert diagnostico["coincide_con_008"] is True and atws["coincide_con_008"] is True
    for meta in (diagnostico, atws):
        assert meta["definicion"] and meta["valor"] and meta["cumple"] in (True, False, "sin datos")
    assert diagnostico["denominador"] == 4 and atws["denominador"] == 1


def test_una_meta_no_cumplida_se_publica_con_numerador_denominador_y_cumple_falso():
    resumen, _ = _resumen(componentes_sinteticos(clasificador1=clasificador_constante(NORM)))
    meta = resumen["metas"]["diagnostico_10s"]
    assert meta["cumple"] is False and (meta["numerador"], meta["denominador"]) == (0, 4)
    assert meta["valor"] == "0 de 4 (0 %)" and meta["definicion"]
    # diagnosticar NORM con p ≥ 0,80 después de la falla cuenta como error de confianza alta (definición de la meta)
    errores = resumen["metas"]["errores_confianza_alta"]
    assert (errores["numerador"], errores["denominador"], errores["cumple"]) == (1, 5, False)
    assert errores["corridas_con_error"] == ["R63", "R64", "R65", "R66"]


def test_los_errores_con_confianza_alta_se_cuentan_por_corrida_y_separan_la_rama_de_la_etapa2():
    resumen, _ = _resumen(componentes_sinteticos(clasificador1=clasificador_constante(LOCA),
                                                 clasificador2=Etapa2Fija("LOCA")))
    meta = resumen["metas"]["errores_confianza_alta"]
    # NORM, TRIP_OK y ATWS diagnosticados como LOCA con confianza alta; LOCA y LOCAC no tienen error de familia
    assert (meta["numerador"], meta["denominador"], meta["cumple"]) == (2, 5, False)
    assert meta["corridas_con_error"] == ["R61", "R65", "R66"]
    assert meta["rama_equivocada"]["corridas"] == ["R64"]
    por_corrida = {r["corrida"]: r for r in resumen["por_corrida"]}
    assert por_corrida["R61"]["errores_confianza_alta_30s"] == 295 and por_corrida["R63"]["errores_confianza_alta_30s"] == 0
    assert por_corrida["R66"]["errores_confianza_alta_30s"] == 30  # los 30 s siguientes a la falla (60)


def _con_alertas():
    dnbr, pct = np.full(300, 2.0), np.full(300, 400.0)
    dnbr[80:100] = 1.0
    pct[90:120] = 1300.0
    c = componentes_sinteticos(curvas={"R65": (dnbr, pct), "R61": (np.full(300, 1.0), np.full(300, 1300.0))})
    real = c.pruebas[3]
    real.serie[82:100, 26] = 1.0
    real.serie[105:107, 26] = 1.0
    real.serie[90:120, 27] = 1300.0
    return _resumen(c)


def test_el_contraste_de_alertas_da_aciertos_falsas_alarmas_y_omisiones_por_corrida_y_tipo():
    resumen, _ = _con_alertas()
    filas = {(a["corrida"], a["tipo"]): a for a in resumen["alertas"]}
    assert len(filas) == 2 * 5
    dnbr, pct = filas[("R65", "DNBR")], filas[("R65", "PCT")]
    assert (dnbr["aciertos"], dnbr["falsas_alarmas"], dnbr["omisiones"]) == (18, 2, 2)
    assert (dnbr["segundos_alerta_est"], dnbr["segundos_alerta_real"]) == (20, 20)
    assert (dnbr["primera_est_s"], dnbr["primera_real_s"]) == (80, 82)
    assert (pct["aciertos"], pct["falsas_alarmas"], pct["omisiones"]) == (30, 0, 0)
    assert dnbr["t_demanda"] == 73.0 and filas[("R61", "DNBR")]["t_demanda"] is None


def test_no_hay_alertas_en_norm_ni_antes_de_la_demanda():
    resumen, _ = _con_alertas()
    assert all(a["alertas_antes_demanda"] == 0 for a in resumen["alertas"])
    assert resumen["alertas_resumen"]["alertas_en_norm"] == 0 and resumen["alertas_resumen"]["alertas_antes_demanda"] == 0
    norm = [a for a in resumen["alertas"] if a["corrida"] == "R61"]
    assert all(a["segundos_alerta_est"] == 0 and a["segundos_alerta_real"] == 0 for a in norm)


def test_los_conflictos_entre_la_regla_y_la_etapa1_se_cuentan():
    resumen, _ = _resumen(componentes_sinteticos(clasificador1=clasificador_constante(NORM)))
    assert resumen["regla_atws"]["conflicto_segundos"] == 225 and resumen["regla_atws"]["corridas_con_conflicto"] == ["R65"]
    por_corrida = {r["corrida"]: r for r in resumen["por_corrida"]}
    assert por_corrida["R65"]["segundos_conflicto_atws"] == 225 and por_corrida["R66"]["segundos_conflicto_atws"] == 0
    sin_conflicto, _ = _resumen(componentes_sinteticos(clasificador1=clasificador_constante(TRANS)))
    assert sin_conflicto["regla_atws"]["conflicto_segundos"] == 0


def test_la_regla_de_atws_informa_reconocidos_y_falsas_alarmas(base):
    resumen, _ = base
    regla = resumen["regla_atws"]
    assert (regla["atws_prueba"], regla["reconocidos"], regla["no_atws_prueba"], regla["falsas_alarmas"]) == (1, 1, 4, 0)


def test_las_proporciones_llevan_el_numero_de_corridas_y_el_aviso_de_que_son_orientativas(base):
    resumen, _ = base
    assert resumen["corridas"] == 5 and "orientativ" in resumen["orientativo"] and "5" in resumen["orientativo"]
    for meta in resumen["metas"].values():
        assert f"de {meta['denominador']}" in meta["valor"]


def test_la_primera_recomendacion_correcta_y_las_explicaciones_por_corrida(componentes_base):
    resumen, filas = _resumen(componentes_sinteticos(clasificador1=clasificador_constante(TRANS)))
    por_corrida = {r["corrida"]: r for r in resumen["por_corrida"]}
    assert por_corrida["R66"]["primera_recomendacion_correcta_s"] == 0.0  # E-0 desde el segundo 60 de la falla
    assert por_corrida["R61"]["primera_recomendacion_correcta_s"] is None
    explicaciones = {"registros": [{"corrida": "R63", "metodo": "shap", "diagnostico": "LOCA"}] * 2
                     + [{"corrida": "R63", "metodo": "oclusion", "diagnostico": "LOCA"}],
                     "esperados": 9, "omitidos": 1, "por_metodo": {"shap": 2, "oclusion": 1}, "usar_shap": True}
    resumen, _ = _resumen(componentes_base, explicaciones)
    assert resumen["explicaciones"] == {"shap": 2, "oclusion": 1, "omitidos": 1, "esperados": 9, "shap_disponible": True}
    r63 = next(r for r in resumen["por_corrida"] if r["corrida"] == "R63")
    assert (r63["explicaciones_shap"], r63["explicaciones_oclusion"]) == (2, 1)


def test_la_etapa2_cuenta_las_ramas_decididas_y_las_que_no_se_ejecutaron():
    resumen, _ = _resumen(componentes_sinteticos(clasificador1=clasificador_constante(LOCA),
                                                 clasificador2=Etapa2Fija("LOCA")))
    etapa2 = resumen["etapa2"]
    assert etapa2["rama_correcta"] > 0 and etapa2["rama_equivocada"] > 0
    assert etapa2["rama_correcta"] + etapa2["rama_equivocada"] + etapa2["uncertain"] + etapa2["no_corrio"] \
        == etapa2["segundos_loca_desde_falla"]


def test_las_limitaciones_declaran_su_causa_verificada_o_no(base):
    resumen, _ = base
    textos = " ".join(x["texto"] for x in resumen["limitaciones"]).lower()
    for palabra in ("pocas corridas", "sin validar", "redundantes", "causal", "estimación térmica"):
        assert palabra in textos, palabra
    assert all(set(x) == {"texto", "alcance", "causa_verificada"} for x in resumen["limitaciones"])
    assert resumen["aviso"] and resumen["aviso_limite"]


def test_sin_alertas_el_resumen_lo_declara_con_los_extremos_alcanzados(base):
    resumen, _ = base
    alertas = resumen["alertas_resumen"]
    assert alertas["con_alerta_est"] == 0 and alertas["con_alerta_real"] == 0
    assert alertas["dnbr_est_min_desde_demanda"] == 2.0 and alertas["pct_real_max_desde_demanda"] == 400.0
    assert alertas["dnbr_real_min_desde_demanda"] == 2.0 and alertas["pct_est_max_desde_demanda"] == 400.0
    textos = " ".join(x["texto"] for x in resumen["limitaciones"])
    assert "Ninguna corrida de prueba alcanzó los límites térmicos" in textos


def test_con_alertas_no_se_declara_que_ninguna_corrida_alcanzo_los_limites():
    resumen, _ = _con_alertas()
    assert resumen["alertas_resumen"]["con_alerta_est"] == 1
    assert resumen["alertas_resumen"]["dnbr_real_min_desde_demanda"] == 1.0
    assert "Ninguna corrida de prueba alcanzó" not in " ".join(x["texto"] for x in resumen["limitaciones"])
