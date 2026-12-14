"""Atribución por SHAP y por oclusión: aditividad, exactitud, sensor decisivo y acuerdo (015)."""
import numpy as np
import pytest

pytest.importorskip("torch")

from ayudas_explicabilidad import IDX, serie_etapa1, serie_etapa2, shapley_exacto
from explicabilidad.atribucion import acuerdo, aportes_oclusion, aportes_shap, ordenar
from explicabilidad.juego import juego_etapa1, juego_etapa2


def test_la_oclusion_es_probabilidad_menos_probabilidad_sin_el_sensor(clf1, ref1):
    juego = juego_etapa1(clf1, serie_etapa1("LOCA", 40, 7), ref1)
    aportes = aportes_oclusion(juego)
    assert aportes.shape == (26,)
    for j in (IDX["P"], IDX["WFWA"], 0, 25):
        z = np.ones((1, 26))
        z[0, j] = 0.0
        assert aportes[j] == pytest.approx(juego.probabilidad - juego.valor(z)[0], abs=1e-9)


def test_shap_cumple_la_aditividad(clf1, ref1):
    pytest.importorskip("shap")
    juego = juego_etapa1(clf1, serie_etapa1("LOCA", 40, 7), ref1)
    aportes = aportes_shap(juego, semilla=42)
    assert aportes.shape == (26,)
    assert aportes.sum() + juego.valor_base == pytest.approx(juego.probabilidad, abs=1e-6)


def test_con_dos_jugadores_shap_coincide_con_shapley_exacto(clf2, ref2):
    pytest.importorskip("shap")
    juego = juego_etapa2(clf2, serie_etapa2("LOCA", 40, 2), ref2)
    np.testing.assert_allclose(aportes_shap(juego, semilla=1), shapley_exacto(juego), atol=1e-6)


def test_el_sensor_decisivo_encabeza_el_ranking_con_ambos_metodos(clf1, ref1):
    pytest.importorskip("shap")
    juego = juego_etapa1(clf1, serie_etapa1("LOCA", 40, 7), ref1)
    assert ordenar(aportes_shap(juego, semilla=42))[0] == IDX["P"]
    assert ordenar(aportes_oclusion(juego))[0] == IDX["P"]
    juego_trans = juego_etapa1(clf1, serie_etapa1("TRANS", 40, 9), ref1)
    assert ordenar(aportes_oclusion(juego_trans))[0] == IDX["WFWA"]


def test_el_canal_decisivo_de_la_etapa_2_encabeza_el_ranking(clf2, ref2):
    juego = juego_etapa2(clf2, serie_etapa2("LOCA", 40, 2), ref2)
    assert ordenar(aportes_oclusion(juego))[0] == 0  # PWR


def test_misma_semilla_mismos_aportes_y_el_orden_de_llamadas_no_importa(clf1, ref1):
    pytest.importorskip("shap")
    juego = juego_etapa1(clf1, serie_etapa1("LOCA", 40, 7), ref1)
    a = aportes_shap(juego, semilla=42)
    aportes_shap(juego, semilla=7)  # otra llamada con otra semilla entre medias
    b = aportes_shap(juego, semilla=42)
    np.testing.assert_array_equal(a, b)


def test_sin_la_biblioteca_shap_lanza_runtime_error(clf1, ref1, monkeypatch):
    import sys

    monkeypatch.setitem(sys.modules, "shap", None)
    juego = juego_etapa1(clf1, serie_etapa1("LOCA", 40, 7), ref1)
    with pytest.raises(RuntimeError, match="SHAP"):
        aportes_shap(juego, semilla=42)


def test_ordenar_es_descendente_y_estable():
    assert list(ordenar(np.array([0.1, 0.5, 0.5, -0.2]))) == [1, 2, 0, 3]


def test_acuerdo_identico_invertido_y_parcial():
    a = np.array([0.5, 0.4, 0.3, 0.2, 0.1])
    assert acuerdo(a, a, 3) == {"coincidencia": 3, "correlacion": pytest.approx(1.0), "k": 3}
    invertido = acuerdo(a, a[::-1], 3)
    assert invertido["coincidencia"] == 1  # top3 {0,1,2} frente a {4,3,2}: solo coincide el 2
    assert invertido["correlacion"] == pytest.approx(-1.0)
    b = np.array([0.5, 0.1, 0.3, 0.4, 0.0])  # top3: 0, 3, 2 frente a 0, 1, 2
    parcial = acuerdo(a, b, 3)
    assert parcial["coincidencia"] == 2
    assert -1.0 < parcial["correlacion"] < 1.0


def test_acuerdo_con_k_uno_compara_solo_el_primero():
    a, b = np.array([0.9, 0.1]), np.array([0.2, 0.8])
    assert acuerdo(a, a, 1)["coincidencia"] == 1
    assert acuerdo(a, b, 1)["coincidencia"] == 0


def test_acuerdo_con_aportes_constantes_no_da_nan():
    c = np.zeros(5)
    assert acuerdo(c, c, 3)["correlacion"] == 0.0
