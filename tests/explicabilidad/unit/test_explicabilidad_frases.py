"""Frases legibles en unidades físicas para cada sensor señalado (015)."""
import numpy as np

from explicabilidad import frases
from explicabilidad.catalogo import Sensor
from explicabilidad.frases import frase_sin_destacado, frase_sensor, nota_redundancia


def _ventana(inicio, fin, filas=30):
    return np.linspace(inicio, fin, filas)


def test_un_sensor_que_baja_mas_de_tres_sigmas_dice_bajo():
    frase = frase_sensor("P", _ventana(158.2, 145.9), 0.213, "LOCA", referencia=158.2)
    assert frase.startswith("Presión del primario (P) bajó 12,3 bar en los últimos 30 s (de 158,2 a 145,9 bar)")
    assert "empuja hacia LOCA (+0,213)" in frase


def test_un_sensor_que_sube_dice_subio():
    frase = frase_sensor("TAVG", _ventana(309.1, 312.9), 0.1, "TRANS", referencia=309.1)
    assert "subió 3,8 °C" in frase and "de 309,1 a 312,9 °C" in frase


def test_un_cambio_dentro_de_tres_sigmas_se_mantuvo_estable_sin_inventar_tendencia():
    frase = frase_sensor("P", _ventana(158.2, 158.9), 0.05, "NORM", referencia=158.2)
    assert "se mantuvo estable" in frase
    assert "subió" not in frase and "bajó" not in frase


def test_con_menos_de_30_filas_cita_los_segundos_reales():
    frase = frase_sensor("P", _ventana(158.2, 150.0, filas=12), 0.2, "LOCA", referencia=158.2)
    assert "en los últimos 12 s" in frase
    assert "30 s" not in frase


def test_compara_el_valor_final_con_la_referencia_normal():
    por_debajo = frase_sensor("P", _ventana(158.2, 145.9), 0.2, "LOCA", referencia=158.2)
    assert "por debajo de lo normal (158,2 bar)" in por_debajo
    por_encima = frase_sensor("TAVG", _ventana(309.1, 315.0), 0.2, "TRANS", referencia=309.1)
    assert "por encima de lo normal (309,1 °C)" in por_encima
    dentro = frase_sensor("P", _ventana(158.2, 158.4), 0.2, "NORM", referencia=158.2)
    assert "dentro de lo normal (158,2 bar)" in dentro


def test_sin_unidad_documentada_omite_la_unidad_y_lo_declara(monkeypatch):
    sin_unidad = Sensor("P", "Presión del primario", "", 0.4, None, 1)
    monkeypatch.setattr(frases, "sensor", lambda variable: sin_unidad)
    frase = frase_sensor("P", _ventana(158.2, 145.9), 0.2, "LOCA", referencia=158.2)
    assert "bar" not in frase
    assert "unidad no documentada" in frase


def test_el_aporte_negativo_y_la_clase_aparecen_en_la_frase():
    frase = frase_sensor("LVPZ", _ventana(61.9, 40.0), -0.05, "NORM", referencia=61.9)
    assert "empuja hacia NORM (-0,050)" in frase


def test_un_canal_de_etapa_2_cita_el_pico_en_porcentaje_sin_distinguir_estable():
    frase = frase_sensor("PWR", _ventana(0.0, 1.8), 0.3, "LOCA", canal=True)
    assert frase == ("La desviación pico de la potencia térmica (PWR) pasó de 0,00 a 1,80 % en los últimos 30 s; "
                     "empuja hacia LOCA (+0,300).")
    quieto = frase_sensor("PWNT", _ventana(0.01, 0.02), 0.01, "LOCAC", canal=True)
    assert "pasó de 0,0 a 0,0 %" in quieto and "estable" not in quieto


def test_nota_de_redundancia_cuando_ambos_del_par_estan_entre_los_primeros():
    nota = nota_redundancia(["THA", "P", "THB"])
    assert "THA y THB" in nota and "redundantes" in nota
    assert nota_redundancia(["THA", "TCA", "P"]) is None
    assert nota_redundancia(["WRCA", "WRCB"]).count("WRCA y WRCB") == 1


def test_frase_cuando_ningun_sensor_se_destaca():
    frase = frase_sin_destacado("NORM")
    assert frase.startswith("Ningún sensor se destaca")
    assert "NORM" in frase and "0,01" in frase


def test_un_valor_que_redondea_a_cero_no_se_escribe_con_signo_menos():
    frase = frase_sensor("WCHG", _ventana(23.77, -0.001), 0.2, "NORM", referencia=23.88)
    assert "a 0,0 t/h" in frase or "a 0,00 t/h" in frase
    assert "-0,0" not in frase
