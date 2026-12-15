"""Pruebas unitarias para construcción de perfiles sin fuga desde entrenamiento (T003)."""
import copy

import pytest

from contrafacticos.perfiles import construir_perfiles
from preparacion_pwr3l.config import VARIABLES_ENTRADA
from preparacion_pwr3l.verificacion import ErrorFuga


def test_construir_perfiles_solo_usa_entrenamiento(entorno_sintetico):
    perfiles = construir_perfiles(
        entorno_sintetico.corridas,
        entorno_sintetico.clasificador.configuracion,
    )
    assert set(perfiles.familias) == {"NORM", "LOCA", "TRANS"}
    for fam in ("NORM", "LOCA", "TRANS"):
        assert perfiles.por_familia_escalado[fam].shape == (30, len(VARIABLES_ENTRADA))
        assert perfiles.por_familia_fisico[fam].shape == (30, len(VARIABLES_ENTRADA))
        assert perfiles.conteo_corridas[fam] >= 1

    train_esperado = set(entorno_sintetico.clasificador.configuracion["corridas"]["train"])
    assert set(perfiles.corridas_train) == train_esperado

    # Alterar corridas de prueba/validación NO debe alterar en absoluto los perfiles
    corridas_mod = copy.deepcopy(entorno_sintetico.corridas)
    for c in corridas_mod:
        if c.id not in train_esperado:
            c.serie[:, :] = 99999.0
    perfiles2 = construir_perfiles(corridas_mod, entorno_sintetico.clasificador.configuracion)
    for fam in perfiles.familias:
        assert (perfiles.por_familia_escalado[fam] == perfiles2.por_familia_escalado[fam]).all()


def test_rechaza_fuga_entre_train_y_test(entorno_sintetico):
    cfg_fuga = copy.deepcopy(entorno_sintetico.clasificador.configuracion)
    primera_test = cfg_fuga["corridas"]["test"][0]
    cfg_fuga["corridas"]["train"].append(primera_test)
    with pytest.raises(ErrorFuga):
        construir_perfiles(entorno_sintetico.corridas, cfg_fuga)
