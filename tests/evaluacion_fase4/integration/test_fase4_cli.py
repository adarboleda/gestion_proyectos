"""Comando `evaluar-fase4` con corridas y modelos sintéticos guardados en disco (016, US5)."""
import json

import pytest

pytest.importorskip("torch")

from ayudas_fase4 import LISTAS, guardar_modelos, parchear_entorno
from evaluacion_fase4 import cli
from evaluacion_fase4.config import ARTEFACTOS, AVISO


@pytest.fixture
def entorno(tmp_path, monkeypatch):
    parchear_entorno(monkeypatch)
    e1, e2, estimador = guardar_modelos(tmp_path / "modelos")
    return {"origen": str(tmp_path / "datos"), "modelos": tmp_path / "modelos", "e1": e1, "e2": e2,
            "estimador": estimador, "salida": tmp_path / "salida"}


def _argv(e, *extra):
    return ["--origen", e["origen"], "--modelos", str(e["modelos"]), "--salida", str(e["salida"]), *extra]


def test_publica_los_ocho_archivos_y_devuelve_cero_con_el_reporte_consultivo(entorno, capsys):
    assert cli.main(_argv(entorno, "--sin-shap")) == 0
    assert sorted(p.name for p in entorno["salida"].iterdir()) == sorted(ARTEFACTOS)
    salida = capsys.readouterr().out
    assert AVISO in salida and "no la causa física" in salida
    assert "Evaluación integrada de la Fase 4" in salida


def test_con_sin_shap_todas_las_explicaciones_son_por_oclusion_y_se_declara(entorno):
    assert cli.main(_argv(entorno, "--sin-shap")) == 0
    datos = json.loads((entorno["salida"] / "resumen.json").read_text(encoding="utf-8"))
    assert datos["configuracion"]["shap_disponible"] is False and datos["explicaciones"]["shap"] == 0
    assert datos["explicaciones"]["oclusion"] > 0
    assert "SHAP no se usó" in (entorno["salida"] / "reporte.txt").read_text(encoding="utf-8")


def test_con_shap_dos_ejecuciones_con_la_misma_semilla_son_identicas_salvo_los_tiempos(entorno, tmp_path):
    pytest.importorskip("shap")
    assert cli.main(_argv(entorno)) == 0
    segunda = dict(entorno, salida=tmp_path / "salida2")
    assert cli.main(_argv(segunda)) == 0
    for nombre in ARTEFACTOS:
        if nombre != "tiempos.csv":
            assert (entorno["salida"] / nombre).read_bytes() == (segunda["salida"] / nombre).read_bytes(), nombre
    datos = json.loads((entorno["salida"] / "resumen.json").read_text(encoding="utf-8"))
    assert datos["configuracion"]["shap_disponible"] is True and datos["explicaciones"]["shap"] > 0


def test_una_corrida_de_prueba_en_entrenamiento_es_fuga_y_no_publica_nada(entorno, capsys):
    ruta = entorno["e1"] / "modelo.json"
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    datos["corridas"] = dict(LISTAS, train=LISTAS["train"] + ["R65"])
    ruta.write_text(json.dumps(datos), encoding="utf-8")
    assert cli.main(_argv(entorno, "--sin-shap")) == 1
    assert "FUGA DE DATOS" in capsys.readouterr().err
    assert not entorno["salida"].exists()


def test_si_falta_el_estimador_termico_el_mensaje_dice_como_obtenerlo_y_no_publica_nada(entorno, capsys):
    (entorno["estimador"] / "modelo.pt").unlink()
    assert cli.main(_argv(entorno, "--sin-shap")) == 1
    error = capsys.readouterr().err
    assert "estimador_termico" in error and "entrenar-estimador-termico" in error
    assert not entorno["salida"].exists()


def test_un_fallo_a_mitad_no_deja_archivos_parciales(entorno, monkeypatch):
    def romper(*args, **kwargs):
        raise ValueError("fallo forzado")

    monkeypatch.setattr(cli, "construir_artefactos", romper)
    assert cli.main(_argv(entorno, "--sin-shap")) == 1
    assert not entorno["salida"].exists()


def test_sin_pytorch_devuelve_el_codigo_tres(entorno, monkeypatch, capsys):
    monkeypatch.setattr(cli, "_disponible", lambda modulo: modulo != "torch")
    assert cli.main(_argv(entorno, "--sin-shap")) == 3
    assert "PyTorch" in capsys.readouterr().err and not entorno["salida"].exists()


def test_sin_la_biblioteca_shap_avisa_y_sigue_por_oclusion(entorno, monkeypatch, capsys):
    monkeypatch.setattr(cli, "_disponible", lambda modulo: modulo != "shap")
    assert cli.main(_argv(entorno)) == 0
    assert "shap" in capsys.readouterr().err.lower()
    datos = json.loads((entorno["salida"] / "resumen.json").read_text(encoding="utf-8"))
    assert datos["configuracion"]["shap_disponible"] is False
