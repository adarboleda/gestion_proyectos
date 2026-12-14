"""Explicación del diagnóstico del asistente en los instantes fijos de 015, junto a la recomendación (016, US2)."""
import dataclasses

import pytest

pytest.importorskip("torch")

from ayudas_fase4 import INICIOS, clasificador_constante, componentes_sinteticos
from evaluacion_fase4.explicaciones import explicar_instantes
from evaluacion_fase4.linea_tiempo import armar_linea_tiempo
from explicabilidad import atribucion
from explicabilidad.evaluacion import instantes_prueba
from preparacion_pwr3l.config import VARIABLES_ENTRADA

INSTANTES_ESPERADOS = {("R61", 60), ("R63", 50), ("R63", 70), ("R64", 60), ("R64", 80), ("R65", 80), ("R65", 100),
                       ("R66", 70), ("R66", 90)}


@pytest.fixture(scope="module")
def con_oclusion(componentes_base):
    filas = armar_linea_tiempo(componentes_base)
    return filas, explicar_instantes(componentes_base, filas, usar_shap=False)


def _etapa(resultado, etapa, corrida=None, instante=None):
    return [r for r in resultado["registros"] if r["etapa"] == etapa
            and (corrida is None or r["corrida"] == corrida) and (instante is None or r["instante_s"] == instante)]


def test_los_instantes_son_los_de_015_y_los_fuera_de_rango_se_omiten_y_se_cuentan(componentes_base, con_oclusion):
    _, resultado = con_oclusion
    esperados = {(c.id, t) for c, t in instantes_prueba(componentes_base.pruebas, componentes_base.inicios)}
    assert esperados == INSTANTES_ESPERADOS
    assert {(r["corrida"], r["instante_s"]) for r in resultado["registros"]} == esperados
    assert resultado["omitidos"] == 0 and resultado["esperados"] == 9
    # un evento que empieza en el segundo 295 deja sus dos instantes fuera de las 300 filas
    inicios = dict(componentes_base.inicios, R63=295.0)
    c = dataclasses.replace(componentes_base, inicios=inicios)
    corto = explicar_instantes(c, armar_linea_tiempo(c), usar_shap=False)
    assert corto["omitidos"] == 2 and corto["esperados"] == 9
    assert not [r for r in corto["registros"] if r["corrida"] == "R63"]


def test_un_diagnostico_firme_lista_los_sensores_con_su_aporte_y_su_frase(con_oclusion, componentes_base):
    filas, resultado = con_oclusion
    registro = _etapa(resultado, "etapa1", "R63", 70)[0]
    assert registro["firme"] is True and registro["diagnostico"] == "LOCA" and registro["clase_explicada"] == "LOCA"
    principal = registro["principales"][0]
    assert principal["sensor"] == "P" and principal["aporte"] > 0 and principal["unidad"]
    assert "P" in principal["frase"] and registro["frase_resumen"]
    assert abs(sum(registro["aportes"].values()) + registro["valor_base"] - registro["probabilidad"]) < 1e-3


def test_con_diagnostico_incierto_se_explican_dos_clases_y_no_se_confirma_ninguna():
    c = componentes_sinteticos(clasificador1=clasificador_constante([0.5, 0.3, 0.2]))
    resultado = explicar_instantes(c, armar_linea_tiempo(c), usar_shap=False)
    etapa1 = _etapa(resultado, "etapa1")
    assert len(etapa1) == 9 * 2 and not any(r["firme"] for r in etapa1)
    assert {r["diagnostico"] for r in etapa1} == {"INCIERTO"}
    assert {r["clase_explicada"] for r in _etapa(resultado, "etapa1", "R61")} == {"NORM", "LOCA"}
    assert "No hay diagnóstico firme" in etapa1[0]["frase_resumen"]


def test_la_etapa2_con_familia_distinta_de_loca_se_publica_no_aplica_sin_aportes(con_oclusion):
    filas, resultado = con_oclusion
    registro = _etapa(resultado, "etapa2", "R61", 60)
    assert len(registro) == 1 and registro[0]["diagnostico"] == "NO_APLICA"
    assert registro[0]["aportes"] == {} and registro[0]["principales"] == [] and registro[0]["metodo"] == ""
    loca = _etapa(resultado, "etapa2", "R63", 70)
    assert loca and loca[0]["clase_explicada"] in ("LOCA", "LOCAC") and set(loca[0]["aportes"]) == {"PWR", "PWNT"}


def test_sin_shap_todas_las_explicaciones_son_por_oclusion(con_oclusion):
    _, resultado = con_oclusion
    explicados = [r for r in resultado["registros"] if r["diagnostico"] != "NO_APLICA"]
    assert explicados and {r["metodo"] for r in explicados} == {"oclusion"}
    assert resultado["por_metodo"] == {"shap": 0, "oclusion": len(explicados)}
    assert resultado["usar_shap"] is False


def test_un_fallo_de_shap_en_un_instante_usa_la_oclusion_con_el_motivo_y_no_afecta_a_los_demas(
        componentes_base, monkeypatch):
    pytest.importorskip("shap")
    original = atribucion.aportes_shap

    def con_fallo(juego, **kwargs):
        if juego.instante == 70 and juego.jugadores_n == 26:
            raise RuntimeError("fallo forzado")
        return original(juego, **kwargs)

    monkeypatch.setattr(atribucion, "aportes_shap", con_fallo)
    filas = armar_linea_tiempo(componentes_base)
    resultado = explicar_instantes(componentes_base, filas, usar_shap=True)
    etapa1 = _etapa(resultado, "etapa1")
    fallido = [r for r in etapa1 if r["instante_s"] == 70]
    assert {r["metodo"] for r in fallido} == {"oclusion"} and all("fallo forzado" in r["motivo_metodo"] for r in fallido)
    resto = [r for r in etapa1 if r["instante_s"] != 70]
    assert {r["metodo"] for r in resto} == {"shap"} and {r["motivo_metodo"] for r in resto} == {""}
    assert resultado["por_metodo"]["shap"] > 0 and resultado["por_metodo"]["oclusion"] > 0


def test_la_clase_explicada_es_la_que_diagnostica_la_linea_de_tiempo(con_oclusion):
    filas, resultado = con_oclusion
    por_segundo = {(f["corrida"], f["segundo"]): f for f in filas}
    for r in _etapa(resultado, "etapa1"):
        fila = por_segundo[(r["corrida"], r["instante_s"])]
        assert r["diagnostico"] == fila["diagnostico"] and r["coincide_con_linea"] is True
        if r["firme"]:
            assert r["clase_explicada"] == fila["diagnostico"]
    for r in _etapa(resultado, "etapa2"):
        fila = por_segundo[(r["corrida"], r["instante_s"])]
        assert r["diagnostico"] == (fila["rama"] if fila["diagnostico"] == "LOCA" else "NO_APLICA")


def test_los_segundos_explicados_estan_marcados_y_los_demas_no(con_oclusion):
    filas, _ = con_oclusion
    marcados = {(f["corrida"], f["segundo"]) for f in filas if f["explicado"]}
    assert marcados == INSTANTES_ESPERADOS
    assert sum(1 for f in filas if f["explicado"]) == 9


def test_los_valores_citados_coinciden_con_los_datos_de_la_corrida(con_oclusion, componentes_base):
    _, resultado = con_oclusion
    por_id = {c.id: c for c in componentes_base.pruebas}
    revisados = 0
    for r in _etapa(resultado, "etapa1"):
        for p in r["principales"]:
            columna = VARIABLES_ENTRADA.index(p["sensor"])
            serie = por_id[r["corrida"]].serie
            assert p["valor_final"] == pytest.approx(serie[r["instante_s"], columna])
            assert p["valor_inicial"] == pytest.approx(serie[r["instante_s"] - 29, columna])
            revisados += 1
    assert revisados > 0
    assert INICIOS["R63"] == 40.0
