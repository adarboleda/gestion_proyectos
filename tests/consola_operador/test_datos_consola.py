"""Pruebas unitarias para construcción de datos sincronizados de consola (T005)."""
import copy

import pytest

from consola_operador.datos import construir_datos_consola
from preparacion_pwr3l.config import PASOS
from preparacion_pwr3l.verificacion import ErrorFuga


def test_construir_datos_consola_completo_y_sin_fuga(entorno_consola):
    datos = construir_datos_consola(
        corridas=entorno_consola.corridas,
        inicios=entorno_consola.inicios,
        etapa1=entorno_consola.etapa1,
        estimador=entorno_consola.estimador,
        etapa2=None,
        canales_etapa2=None,
        regla_atws=None,
        origen_datos=None,
        usar_shap=False,
        max_variables_cf=4,
    )

    assert "es" in datos["aviso"] and "en" in datos["aviso"]
    assert "i18n" in datos and set(datos["i18n"]["es"].keys()) == set(datos["i18n"]["en"].keys())
    casos = datos["corridas"]
    ids_test = set(entorno_consola.etapa1.configuracion["corridas"]["test"])
    assert {c["id"] for c in casos} == ids_test

    for c in casos:
        assert len(c["tiempo"]) == PASOS
        assert len(c["etapa1"]["recomendacion"]) == PASOS
        assert len(c["etapa2"]["recomendacion"]) == PASOS
        assert len(c["procedimiento"]) == PASOS
        assert len(c["dnbr"]["estimado"]) == PASOS
        assert len(c["dnbr"]["real"]) == PASOS
        assert len(c["pct"]["estimado"]) == PASOS
        assert len(c["pct"]["real"]) == PASOS
        assert all(v > 0.0 for v in c["dnbr"]["estimado"])
        assert set(c["senales"].keys()) == {"P", "LVPZ", "PWNT"}
        # Las alertas térmicas solo ocurren si hay disparo y en t >= t_disparo
        for al in c["alertas"]:
            assert c["t_disparo"] is not None
            assert al["t_s"] >= c["t_disparo"]
        # Cada corrida tiene sus paneles de explicación local y contrafáctica
        assert len(c["explicaciones"]) >= 1
        for exp in c["explicaciones"]:
            assert "local" in exp and "contrafactico" in exp
            assert "frase_es" in exp["contrafactico"] and "frase_en" in exp["contrafactico"]


def test_construir_datos_rechaza_fuga_en_etapa1(entorno_consola):
    clf_fuga = copy.deepcopy(entorno_consola.etapa1)
    clf_fuga.configuracion["corridas"]["train"].append(clf_fuga.configuracion["corridas"]["test"][0])
    with pytest.raises(ErrorFuga):
        construir_datos_consola(
            corridas=entorno_consola.corridas,
            inicios=entorno_consola.inicios,
            etapa1=clf_fuga,
            estimador=entorno_consola.estimador,
            usar_shap=False,
        )
