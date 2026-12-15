"""Carga de componentes, verificación de fuga y calibración sin fuga de la regla de ATWS (016, US5)."""
import copy

import pytest

pytest.importorskip("torch")

from ayudas_explicabilidad import configuracion_etapa1, configuracion_etapa2
from ayudas_fase4 import (
    LISTAS,
    LISTAS_ETAPA2,
    casos_regla,
    guardar_modelos,
    parchear_entorno,
    reparto_sintetico,
    todas_las_corridas,
)
from evaluacion_fase4.componentes import (
    ErrorModelo,
    calibrar_regla,
    cargar_componentes,
    verificar_modelos,
)
from preparacion_pwr3l.verificacion import ErrorFuga
from regla_atws.regla import calibrar


def _configuraciones(listas=None, listas_etapa2=None, listas_estimador=None):
    return {
        "etapa1": configuracion_etapa1(listas or LISTAS),
        "etapa2": configuracion_etapa2(listas_etapa2 or LISTAS_ETAPA2),
        "estimador_termico": {"corridas": listas_estimador or LISTAS},
    }


def _verificar(configuraciones, reparto=None):
    corridas = todas_las_corridas()
    verificar_modelos(corridas, reparto or reparto_sintetico(corridas), configuraciones)


def test_los_modelos_que_coinciden_con_el_reparto_se_aceptan():
    _verificar(_configuraciones())


def test_un_id_inexistente_pide_regenerar_el_modelo():
    listas = dict(LISTAS, train=LISTAS["train"] + ["R999"])
    with pytest.raises(ErrorModelo, match="regenere el modelo"):
        _verificar(_configuraciones(listas=listas))


def test_las_listas_distintas_del_reparto_piden_regenerar_el_modelo():
    listas = dict(LISTAS, train=LISTAS["train"][:-1], val=LISTAS["val"] + [LISTAS["train"][-1]])
    with pytest.raises(ErrorModelo, match="regenere el modelo"):
        _verificar(_configuraciones(listas=listas))


@pytest.mark.parametrize("modelo", ["etapa1", "etapa2", "estimador_termico"])
@pytest.mark.parametrize("conjunto", ["train", "val"])
def test_una_corrida_de_prueba_en_entrenamiento_o_validacion_es_fuga(modelo, conjunto):
    configuraciones = _configuraciones()
    listas = copy.deepcopy(configuraciones[modelo]["corridas"])
    listas[conjunto] = listas[conjunto] + ["R65"]
    configuraciones[modelo]["corridas"] = listas
    with pytest.raises(ErrorFuga, match="FUGA DE DATOS") as error:
        _verificar(configuraciones)
    assert "R65" in str(error.value)


def test_una_prueba_de_la_etapa2_que_es_de_entrenamiento_o_validacion_de_la_etapa1_es_fuga():
    corridas = todas_las_corridas()
    reparto = reparto_sintetico(corridas)
    # R63 es de validación en el reparto y en la Etapa 1, pero la Etapa 2 la usa como prueba
    por_id = {c.id: c for c in corridas}
    reparto.corridas["test"] = [c for c in reparto.corridas["test"] if c.id != "R63"]
    reparto.corridas["val"] = reparto.corridas["val"] + [por_id["R63"]]
    listas = dict(LISTAS, val=LISTAS["val"] + ["R63"], test=[i for i in LISTAS["test"] if i != "R63"])
    configuraciones = _configuraciones(listas=listas, listas_estimador=listas, listas_etapa2={"train": [], "val": [], "test": ["R63", "R64"]})
    with pytest.raises(ErrorFuga, match="FUGA DE DATOS") as error:
        verificar_modelos(corridas, reparto, configuraciones)
    assert "R63" in str(error.value) and "Etapa 2" in str(error.value)


def test_la_regla_se_calibra_solo_con_entrenamiento():
    casos = casos_regla(todas_las_corridas(), LISTAS)
    entrenamiento = [c for c in casos if c.conjunto == "train"]
    assert calibrar_regla(entrenamiento).umbral == calibrar(entrenamiento).umbral
    ajeno = next(c for c in casos if c.conjunto == "test")
    with pytest.raises(ValueError, match="solo admite corridas de entrenamiento"):
        calibrar_regla(entrenamiento + [ajeno])


def test_cargar_componentes_arma_todo_con_los_modelos_guardados(tmp_path, monkeypatch):
    parchear_entorno(monkeypatch)
    guardar_modelos(tmp_path / "modelos")
    c = cargar_componentes(tmp_path / "datos", tmp_path / "modelos", 42)
    assert [x.id for x in c.pruebas] == ["R61", "R63", "R64", "R65", "R66"]
    assert sorted(c.resultados_regla) == sorted(x.id for x in c.pruebas)
    # la regla sale solo de entrenamiento: igual con o sin los casos de validación y prueba
    entrenamiento = [x for x in casos_regla(todas_las_corridas(), LISTAS) if x.conjunto == "train"]
    assert c.regla.umbral == calibrate_umbral(entrenamiento)
    assert c.referencia1.corridas == ["R31", "R32"]
    assert sorted(c.fallas) == ["R63", "R64", "R65", "R66"]


def calibrate_umbral(entrenamiento):
    return calibrar(entrenamiento).umbral


@pytest.mark.parametrize("carpeta,comando", [
    ("etapa1", "entrenar-etapa1"), ("etapa2", "entrenar-etapa2"),
    ("estimador_termico", "entrenar-estimador-termico"),
])
def test_si_falta_un_modelo_el_error_dice_cual_y_como_obtenerlo(tmp_path, monkeypatch, carpeta, comando):
    parchear_entorno(monkeypatch)
    guardar_modelos(tmp_path / "modelos")
    (tmp_path / "modelos" / carpeta / "modelo.pt").unlink()
    with pytest.raises(ErrorModelo) as error:
        cargar_componentes(tmp_path / "datos", tmp_path / "modelos", 42)
    assert carpeta in str(error.value) and comando in str(error.value)
