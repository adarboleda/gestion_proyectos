"""Referencia de operación normal: solo corridas NORM de entrenamiento (015)."""
import numpy as np
import pytest

from ayudas_explicabilidad import configuracion_etapa1, configuracion_etapa2, corrida_norm
from explicabilidad.referencia import referencia_etapa1, referencia_etapa2, verificar_modelo
from preparacion_pwr3l.verificacion import ErrorFuga


def _corridas():
    return [
        corrida_norm("R31", 1, nivel=1.0),
        corrida_norm("R32", 2, nivel=3.0),
        corrida_norm("R33", 3, nivel=5.0),  # NORM de validación: no debe entrar
        corrida_norm("R34", 4, nivel=7.0),  # NORM de prueba: no debe entrar
        corrida_norm("R200", 5, nivel=100.0, clase="LOCA"),  # evento de entrenamiento: no debe entrar
    ]


def _listas():
    return {"train": ["R31", "R32", "R200"], "val": ["R33"], "test": ["R34"]}


def test_la_referencia_es_la_mediana_de_las_normales_de_entrenamiento():
    cfg = configuracion_etapa1(_listas())
    ref = referencia_etapa1(_corridas(), cfg)
    assert ref.corridas == ["R31", "R32"]
    esperado = np.median(np.concatenate([c.serie[:, :26] for c in _corridas()[:2]]), axis=0)
    np.testing.assert_allclose(ref.valores, esperado)
    assert ref.valores.shape == (26,)
    assert ref.variables[0] == "P"


def test_ignora_validacion_prueba_y_corridas_de_evento():
    ref = referencia_etapa1(_corridas(), configuracion_etapa1(_listas()))
    assert "R33" not in ref.corridas and "R34" not in ref.corridas and "R200" not in ref.corridas
    assert ref.valores.max() < 3.0  # la mediana de 1 y 3 queda cerca de 2, no de 5, 7 ni 100


def test_esta_escalada_con_el_escalador_guardado():
    cfg = configuracion_etapa1(_listas())
    cfg["escalador"]["media"] = [2.0] * 26
    cfg["escalador"]["escala"] = [0.5] * 26
    ref = referencia_etapa1(_corridas(), cfg)
    np.testing.assert_allclose(ref.escalada, (ref.valores - 2.0) / 0.5)


def test_sin_normales_de_entrenamiento_falla():
    cfg = configuracion_etapa1({"train": ["R200"], "val": ["R33"], "test": ["R34"]})
    with pytest.raises(ValueError, match="NORM"):
        referencia_etapa1(_corridas(), cfg)


def test_una_corrida_de_prueba_listada_en_entrenamiento_es_fuga():
    cfg = configuracion_etapa1({"train": ["R31", "R32", "R34"], "val": ["R33"], "test": ["R34"]})
    with pytest.raises(ErrorFuga):
        verificar_modelo(_corridas(), cfg)
    with pytest.raises(ErrorFuga):
        referencia_etapa1(_corridas(), cfg)


def test_para_la_etapa_2_es_la_mediana_de_la_desviacion_pico_de_las_normales_de_entrenamiento():
    cfg = configuracion_etapa2(_listas())
    canales = {"R31": np.full((300, 2), 1.0), "R32": np.full((300, 2), 3.0)}
    ref = referencia_etapa2(_corridas(), cfg, lambda corrida: canales[corrida.id])
    np.testing.assert_allclose(ref.valores, [2.0, 2.0])
    assert ref.variables == ("PWR", "PWNT")
    assert ref.corridas == ["R31", "R32"]


def test_un_id_del_modelo_que_no_existe_pide_regenerar_el_modelo():
    cfg = configuracion_etapa1({"train": ["R31", "R999"], "val": ["R33"], "test": ["R34"]})
    with pytest.raises(ValueError, match="regener"):
        verificar_modelo(_corridas(), cfg)
