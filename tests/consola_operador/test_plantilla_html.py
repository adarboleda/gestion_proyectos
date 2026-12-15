"""Pruebas unitarias para plantilla HTML autosuficiente ES/EN y SVG DNBR/PCT (T007)."""
import json
import re

from consola_operador.datos import construir_datos_consola
from consola_operador.plantilla import renderizar_html


def test_renderizar_html_bilingue_autosuficiente_y_escape_seguro(entorno_consola):
    datos = construir_datos_consola(
        corridas=entorno_consola.corridas,
        inicios=entorno_consola.inicios,
        etapa1=entorno_consola.etapa1,
        estimador=entorno_consola.estimador,
        usar_shap=False,
        max_variables_cf=3,
    )
    # Inyectar secuencia peligrosa en una cadena para comprobar escape </script>
    datos["meta"]["nota_test"] = "cierre </script> seguro"

    html = renderizar_html(datos)
    assert html.startswith("<!doctype html>")
    assert '<html lang="es">' in html
    assert "</script> seguro" not in html
    assert "<\\/script> seguro" in html

    # Controles paso a paso y selector de idioma ES/EN presentes
    for elem_id in ("btn-play", "btn-prev", "btn-next", "btn-reset", "sel-speed", "t-scrub", "lang-btn", "sel-run"):
        assert f'id="{elem_id}"' in html

    # Paneles requeridos: diagnóstico, EOP, alertas, SVG DNBR y PCT, explicación local y contrafáctica
    for elem_id in ("svg-dnbr", "svg-pct", "panel-local-xai", "panel-cf-xai", "eop-badges", "alerts-list"):
        assert f'id="{elem_id}"' in html

    # Validar que el JSON incrustado puede extraerse y parsearse limpiamente
    m = re.search(r'<script id="console-data" type="application/json">(.*?)</script>', html, flags=re.DOTALL)
    assert m is not None
    incrustado = json.loads(m.group(1).replace("<\\/", "</"))
    assert len(incrustado["corridas"]) == len(datos["corridas"])
