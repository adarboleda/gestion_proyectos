"""Particiones de validación cruzada por grupos y familia, sin fuga (US1, FR-002)."""
import random

import pytest

from busqueda_fnn.particiones import formar_particiones, grupos_sin_prueba, verificar_particiones
from preparacion_pwr3l.grupos import formar_grupos
from preparacion_pwr3l.particion import repartir
from preparacion_pwr3l.verificacion import ErrorFuga


@pytest.fixture
def reparto(sinteticas_fnn):
    return repartir(formar_grupos(sinteticas_fnn), 42)


def test_cubren_cada_corrida_una_vez(reparto):
    grupos = grupos_sin_prueba(reparto)
    particiones = formar_particiones(grupos, 3, 42)
    assert [p.indice for p in particiones] == [0, 1, 2]
    evaluadas = [rid for p in particiones for rid in p.evaluacion]
    esperadas = [c.id for g in grupos for c in g.corridas]
    assert sorted(evaluadas) == sorted(esperadas)
    assert len(evaluadas) == len(set(evaluadas))


def test_sin_grupos_partidos_ni_cruce(reparto):
    grupos = grupos_sin_prueba(reparto)
    particiones = formar_particiones(grupos, 3, 42)
    for p in particiones:
        assert not set(p.entrenamiento) & set(p.evaluacion)
        for g in grupos:
            ids = {c.id for c in g.corridas}
            assert ids <= set(p.evaluacion) or not ids & set(p.evaluacion)
            assert (g.clave in p.grupos_evaluacion) == (ids <= set(p.evaluacion))
    verificar_particiones(particiones, reparto)


def test_cada_particion_evalua_las_tres_familias(reparto):
    grupos = grupos_sin_prueba(reparto)
    familia = {c.id: g.familia for g in grupos for c in g.corridas}
    for p in formar_particiones(grupos, 3, 42):
        assert {familia[rid] for rid in p.evaluacion} == {"NORM", "LOCA", "ATWS"}


def test_reproducible_e_independiente_del_orden(reparto):
    grupos = grupos_sin_prueba(reparto)
    a = formar_particiones(grupos, 3, 42)
    mezclados = list(grupos)
    random.Random(1).shuffle(mezclados)
    b = formar_particiones(mezclados, 3, 42)
    assert [sorted(p.evaluacion) for p in a] == [sorted(p.evaluacion) for p in b]
    otra = formar_particiones(grupos, 3, 7)
    assert [sorted(p.evaluacion) for p in otra] != [sorted(p.evaluacion) for p in a]


def test_verificar_rechaza_corrida_de_prueba(reparto):
    particiones = formar_particiones(grupos_sin_prueba(reparto), 3, 42)
    prueba = reparto.corridas["test"][0].id
    particiones[0].evaluacion.append(prueba)
    with pytest.raises(ErrorFuga):
        verificar_particiones(particiones, reparto)


def test_verificar_rechaza_grupo_en_dos_particiones(reparto):
    particiones = formar_particiones(grupos_sin_prueba(reparto), 3, 42)
    repetida = particiones[0].evaluacion[0]
    particiones[1].evaluacion.append(repetida)
    with pytest.raises(ErrorFuga):
        verificar_particiones(particiones, reparto)


def test_verificar_rechaza_cruce_entrenamiento_evaluacion(reparto):
    particiones = formar_particiones(grupos_sin_prueba(reparto), 3, 42)
    particiones[0].entrenamiento.append(particiones[0].evaluacion[0])
    with pytest.raises(ErrorFuga):
        verificar_particiones(particiones, reparto)


def test_argumentos_invalidos(reparto):
    grupos = grupos_sin_prueba(reparto)
    with pytest.raises(ValueError):
        formar_particiones(grupos, 1, 42)
    with pytest.raises(ValueError, match="grupos"):
        formar_particiones(grupos, 50, 42)
