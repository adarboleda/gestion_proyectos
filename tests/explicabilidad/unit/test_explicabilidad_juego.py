"""Juego de atribución: valor de una coalición de sensores (015)."""
import numpy as np
import pytest

pytest.importorskip("torch")

from ayudas_explicabilidad import IDX, serie_etapa1, serie_etapa2
from clasificador_etapa1.muestras import ventanas
from explicabilidad.juego import juego_etapa1, juego_etapa2


def _probabilidad_manual(clf, ventana):
    import torch

    with torch.no_grad():
        return torch.softmax(clf.modelo(torch.from_numpy(ventana[None].astype(np.float32))), dim=1).numpy()[0]


def test_con_todos_los_sensores_presentes_es_la_probabilidad_del_clasificador(clf1, ref1):
    serie = serie_etapa1("LOCA", 40, 7)
    juego = juego_etapa1(clf1, serie, ref1)
    esperada = clf1.clasificar(serie)["probabilidades"]["LOCA"]
    assert juego.clase == "LOCA"
    assert juego.probabilidad == pytest.approx(esperada, abs=1e-6)
    assert juego.valor(np.ones((1, 26)))[0] == pytest.approx(esperada, abs=1e-6)


def test_con_todos_los_sensores_en_referencia_es_el_valor_base(clf1, ref1):
    serie = serie_etapa1("LOCA", 40, 7)
    juego = juego_etapa1(clf1, serie, ref1)
    ventana_ref = np.zeros((30, 26), dtype=np.float32)
    indice = clf1.familias.index("LOCA")
    assert juego.valor_base == pytest.approx(_probabilidad_manual(clf1, ventana_ref)[indice], abs=1e-6)
    assert juego.valor(np.zeros((1, 26)))[0] == pytest.approx(juego.valor_base, abs=1e-9)


def test_la_ventana_de_una_coalicion_mezcla_serie_real_y_referencia(clf1, ref1):
    serie = serie_etapa1("LOCA", 40, 7)
    juego = juego_etapa1(clf1, serie, ref1)
    z = np.zeros((1, 26))
    z[0, IDX["P"]] = 1.0
    ventana = np.zeros((30, 26), dtype=np.float32)
    ventana[:, IDX["P"]] = serie[-30:, IDX["P"]]
    indice = clf1.familias.index("LOCA")
    assert juego.valor(z)[0] == pytest.approx(_probabilidad_manual(clf1, ventana)[indice], abs=1e-6)


def test_la_referencia_se_usa_escalada(clf1, ref1):
    from explicabilidad.referencia import Referencia

    ref = Referencia("etapa1", ref1.variables, np.full(26, 9.0), np.full(26, 0.25), [])
    serie = serie_etapa1("NORM", 40, 3)
    juego = juego_etapa1(clf1, serie, ref)
    ventana = np.full((30, 26), 0.25, dtype=np.float32)
    indice = clf1.familias.index("NORM")
    assert juego.valor_base == pytest.approx(_probabilidad_manual(clf1, ventana)[indice], abs=1e-6)


def test_es_causal_solo_usa_las_filas_hasta_el_instante(clf1, ref1):
    serie = serie_etapa1("LOCA", 60, 11)
    alterada = serie.copy()
    alterada[45:] += 50.0
    a = juego_etapa1(clf1, serie, ref1, instante=44)
    b = juego_etapa1(clf1, alterada, ref1, instante=44)
    z = np.random.default_rng(0).integers(0, 2, size=(8, 26)).astype(float)
    np.testing.assert_allclose(a.valor(z), b.valor(z))
    assert a.instante == 44


def test_con_menos_de_30_filas_repite_la_fila_cero_como_en_la_etapa_1(clf1, ref1):
    serie = serie_etapa1("LOCA", 12, 5)
    juego = juego_etapa1(clf1, serie, ref1)
    esperada = ventanas(serie.astype(np.float32), np.array([11]))[0]
    indice = clf1.familias.index(juego.clase)
    assert juego.probabilidad == pytest.approx(_probabilidad_manual(clf1, esperada)[indice], abs=1e-6)
    assert juego.filas_reales == 12


@pytest.mark.parametrize("serie", [np.zeros((40, 25)), np.zeros(40), np.zeros((3, 26))])
def test_forma_invalida_se_rechaza(clf1, ref1, serie):
    with pytest.raises(ValueError):
        juego_etapa1(clf1, serie, ref1)


def test_valores_no_finitos_se_rechazan(clf1, ref1):
    serie = serie_etapa1("NORM", 40, 1)
    serie[10, 3] = np.nan
    with pytest.raises(ValueError, match="finit"):
        juego_etapa1(clf1, serie, ref1)


def test_la_etapa_2_construye_los_canales_de_desviacion_pico(clf2, ref2):
    serie = serie_etapa2("LOCA", 40, 2)
    juego = juego_etapa2(clf2, serie, ref2)
    esperada = clf2.clasificar(serie, "LOCA")["probabilidades"][juego.clase]
    assert juego.jugadores == ("PWR", "PWNT")
    assert juego.probabilidad == pytest.approx(esperada, abs=1e-6)
    assert juego.jugadores_n == 2
