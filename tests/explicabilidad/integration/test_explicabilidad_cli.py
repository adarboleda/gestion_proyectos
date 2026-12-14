"""Comando `explicar-diagnostico` con corridas y modelos sintéticos guardados en disco (015)."""
import json

import pytest

pytest.importorskip("torch")

from ayudas_explicabilidad import (
    LISTAS_INTEGRACION,
    corridas_integracion,
    guardar_modelos,
    series_etapa2_integracion,
)
from explicabilidad import cli
from explicabilidad.config import ARTEFACTOS


@pytest.fixture
def entorno(tmp_path, monkeypatch):
    corridas, inicios = corridas_integracion()
    series = series_etapa2_integracion(corridas, inicios)
    monkeypatch.setattr(cli, "cargar_corridas", lambda origen: corridas)
    monkeypatch.setattr(cli, "inicios_evento", lambda origen, usables: inicios)
    monkeypatch.setattr(cli, "series_etapa2", lambda origen, usables: series)
    monkeypatch.setattr(cli, "canales_corrida", lambda origen, corrida: __import__("numpy").zeros((300, 2)))
    e1, e2 = guardar_modelos(tmp_path / "modelos")
    return {"origen": str(tmp_path / "datos"), "e1": e1, "e2": e2, "salida": tmp_path / "salida",
            "corridas": corridas, "inicios": inicios}


def _argv(e, *extra):
    return ["--origen", e["origen"], "--etapa1", str(e["e1"]), "--etapa2", str(e["e2"]),
            "--salida", str(e["salida"]), *extra]


def test_publica_los_siete_archivos_y_devuelve_cero(entorno, capsys):
    assert cli.main(_argv(entorno, "--sin-shap")) == 0
    assert sorted(p.name for p in entorno["salida"].iterdir()) == sorted(ARTEFACTOS)
    salida = capsys.readouterr().out
    assert "Explicación consultiva" in salida and "no la causa física" in salida


def test_con_shap_publica_el_acuerdo(entorno):
    pytest.importorskip("shap")
    assert cli.main(_argv(entorno)) == 0
    datos = json.loads((entorno["salida"] / "explicabilidad.json").read_text(encoding="utf-8"))
    assert datos["shap_disponible"] is True
    assert len((entorno["salida"] / "acuerdo.csv").read_text(encoding="utf-8").strip().splitlines()) > 1


def test_dos_ejecuciones_con_la_misma_semilla_son_identicas_salvo_los_tiempos(entorno, tmp_path):
    pytest.importorskip("shap")
    assert cli.main(_argv(entorno)) == 0
    segunda = dict(entorno, salida=tmp_path / "salida2")
    assert cli.main(_argv(segunda)) == 0
    for nombre in ARTEFACTOS:
        if nombre == "tiempos.csv":
            continue
        assert (entorno["salida"] / nombre).read_bytes() == (segunda["salida"] / nombre).read_bytes(), nombre


def test_sin_shap_se_publica_por_oclusion_y_lo_declara(entorno):
    assert cli.main(_argv(entorno, "--sin-shap")) == 0
    datos = json.loads((entorno["salida"] / "explicabilidad.json").read_text(encoding="utf-8"))
    assert datos["shap_disponible"] is False
    texto = (entorno["salida"] / "explicaciones.csv").read_text(encoding="utf-8")
    assert ",oclusion," in texto and ",shap," not in texto
    assert "SHAP no se usó" in (entorno["salida"] / "reporte.txt").read_text(encoding="utf-8")


def test_una_corrida_de_prueba_en_entrenamiento_es_fuga_y_no_publica_nada(entorno, capsys):
    listas = dict(LISTAS_INTEGRACION, train=["R31", "R32", "R63"])
    p = entorno["e1"] / "modelo.json"
    datos = json.loads(p.read_text(encoding="utf-8"))
    datos["corridas"] = listas
    p.write_text(json.dumps(datos), encoding="utf-8")
    assert cli.main(_argv(entorno, "--sin-shap")) == 1
    assert "FUGA" in capsys.readouterr().err
    assert not entorno["salida"].exists()


def test_falta_de_modelo_da_codigo_uno_con_mensaje_en_espanol(entorno, capsys):
    (entorno["e2"] / "modelo.pt").unlink()
    assert cli.main(_argv(entorno, "--sin-shap")) == 1
    assert "modelo" in capsys.readouterr().err.lower()
    assert not entorno["salida"].exists()


def test_un_fallo_a_mitad_no_deja_archivos_parciales(entorno, monkeypatch):
    def romper(*args, **kwargs):
        raise ValueError("fallo forzado")

    monkeypatch.setattr(cli, "evaluar_etapa2", romper)
    assert cli.main(_argv(entorno, "--sin-shap")) == 1
    assert not entorno["salida"].exists()


def test_ids_inexistentes_en_el_modelo_piden_regenerarlo(entorno, capsys):
    p = entorno["e1"] / "modelo.json"
    datos = json.loads(p.read_text(encoding="utf-8"))
    datos["corridas"]["train"].append("R999")
    p.write_text(json.dumps(datos), encoding="utf-8")
    assert cli.main(_argv(entorno, "--sin-shap")) == 1
    assert "regener" in capsys.readouterr().err.lower()
