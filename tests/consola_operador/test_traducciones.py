"""Pruebas unitarias de diccionario bilingüe ES/EN y glosario técnico nuclear (T003)."""
from consola_operador.traducciones import (
    EOP_I18N,
    SENSORES_EN,
    TEXTOS,
    traducir_contrafactico_bilingue,
    traducir_frase_local_en,
)
from explicabilidad.catalogo import SENSORES
from mapeo_eop.config import TABLA_EOP


def test_paridad_claves_es_y_en():
    assert set(TEXTOS.keys()) == {"es", "en"}
    claves_es = set(TEXTOS["es"].keys())
    claves_en = set(TEXTOS["en"].keys())
    assert claves_es == claves_en
    assert len(claves_es) >= 40
    for k in claves_es:
        assert isinstance(TEXTOS["es"][k], str) and TEXTOS["es"][k].strip()
        assert isinstance(TEXTOS["en"][k], str) and TEXTOS["en"][k].strip()


def test_glosario_nuclear_y_aviso_consultivo():
    aviso_es = TEXTOS["es"]["banner"]
    aviso_en = TEXTOS["en"]["banner"]
    assert "consultivo" in aviso_es.lower()
    assert "advisory" in aviso_en.lower()

    # Glosario validado de traduccion_en_fase5.py: reactor trip, setpoint
    unido_en = " ".join(TEXTOS["en"].values()) + " " + " ".join(v["desc_en"] for v in EOP_I18N.values())
    assert "reactor trip" in unido_en.lower()
    assert "setpoint" in unido_en.lower() or "limit" in unido_en.lower()
    assert "shutdown" not in TEXTOS["en"]["eopE0Desc"].lower()


def test_cobertura_eop_y_sensores():
    codigos_esperados = {c for lista in TABLA_EOP.values() for c in lista} | {"NORM", "INCIERTO"}
    assert codigos_esperados <= set(EOP_I18N.keys())
    for info in EOP_I18N.values():
        assert info["nombre_es"] and info["nombre_en"]
        assert info["desc_es"] and info["desc_en"]

    assert set(SENSORES.keys()) <= set(SENSORES_EN.keys())


def test_traducciones_explicaciones_local_y_contrafactica():
    frase_en = traducir_frase_local_en(
        variable="P",
        aporte=0.213,
        clase="LOCA",
        valor_inicial=158.2,
        valor_final=145.9,
        unidad="bar",
        decimales=1,
    )
    assert "Primary pressure (P)" in frase_en
    assert "bar" in frase_en
    assert "LOCA" in frase_en

    cf_mock = {
        "encontrado": True,
        "tipo_cambio": "cambio_procedimiento",
        "familia_original": "LOCA",
        "procedimiento_original": ["E-1", "ES-1.2"],
        "familia_contrafactual": "TRANS",
        "procedimiento_contrafactual": ["E-0"],
        "atws_activo": False,
        "num_variables": 3,
        "alpha_necesario": 0.9,
        "cambios": [
            {
                "variable": "P",
                "nombre": "Presión del primario",
                "unidad": "bar",
                "decimales": 1,
                "valor_final_original": 80.0,
                "valor_final_contrafactual": 150.0,
                "delta_final": 70.0,
                "direccion": "subir",
            }
        ],
        "narrativa": "Contrafactual ES",
    }
    res = traducir_contrafactico_bilingue(cf_mock)
    assert res["frase_es"] == "Contrafactual ES"
    assert "Primary pressure (P)" in res["frase_en"]
    assert "E-0" in res["frase_en"]
