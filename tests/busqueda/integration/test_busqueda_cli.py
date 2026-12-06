"""Comando `buscar-tamano-fnn` con corridas sintéticas (US2/US3, contracts/cli.md y salidas.md)."""
import json

import pytest

pytest.importorskip("torch")

import busqueda_fnn.busqueda as busqueda  # noqa: E402
import busqueda_fnn.cli as cli  # noqa: E402
import busqueda_fnn.red as red  # noqa: E402
from ayudas_busqueda import construir_sinteticas_fnn  # noqa: E402
from busqueda_fnn.config import AVISO  # noqa: E402
from preparacion_pwr3l.grupos import formar_grupos  # noqa: E402
from preparacion_pwr3l.particion import repartir  # noqa: E402
from preparacion_pwr3l.verificacion import ErrorFuga  # noqa: E402

ARGUMENTOS = ["--origen", "sintetico", "--epocas", "1", "--particiones", "3"]


@pytest.fixture
def con_sinteticas(monkeypatch):
    corridas = construir_sinteticas_fnn()
    monkeypatch.setattr(cli, "cargar_corridas", lambda origen: corridas)
    return corridas


def ejecutar(salida, *extra):
    return cli.main([*ARGUMENTOS, "--salida", str(salida), *extra])


@pytest.fixture(scope="module")
def ejecucion(tmp_path_factory):
    """Una ejecución completa con las 13 configuraciones, registrando cada entrenamiento y evaluación."""
    corridas = construir_sinteticas_fnn()
    prueba = {c.id for c in repartir(formar_grupos(corridas), 42).corridas["test"]}
    llamadas, orden = [], []
    original_evaluar, original_elegir = busqueda.entrenar_y_evaluar, cli.elegir

    def espia_evaluar(entrenamiento, evaluacion, *args, **kwargs):
        llamadas.append(({c.id for c in entrenamiento}, {c.id for c in evaluacion}))
        orden.append("evaluar_prueba" if {c.id for c in evaluacion} & prueba else "evaluar_cv")
        return original_evaluar(entrenamiento, evaluacion, *args, **kwargs)

    def espia_elegir(*args, **kwargs):
        orden.append("elegir")
        return original_elegir(*args, **kwargs)

    salida = tmp_path_factory.mktemp("busqueda") / "resultados"
    with pytest.MonkeyPatch.context() as parche:
        parche.setattr(cli, "cargar_corridas", lambda origen: corridas)
        parche.setattr(busqueda, "entrenar_y_evaluar", espia_evaluar)
        parche.setattr(cli, "elegir", espia_elegir)
        codigo = cli.main([*ARGUMENTOS, "--salida", str(salida)])
    datos = json.loads((salida / "busqueda.json").read_text(encoding="utf-8"))
    return {"codigo": codigo, "salida": salida, "datos": datos, "prueba": prueba, "llamadas": llamadas, "orden": orden}


def test_codigo_cero_y_reporte(ejecucion):
    assert ejecucion["codigo"] == 0
    reporte = (ejecucion["salida"] / "reporte.txt").read_text(encoding="utf-8")
    eleccion = ejecucion["datos"]["eleccion"]
    assert AVISO in reporte
    assert eleccion["elegida"] in reporte and eleccion["por_error_global"] in reporte
    assert "10x6" in reporte and "referencia" in reporte.lower()
    assert ejecucion["datos"]["aviso"] == AVISO


def test_json_tiene_resultados_resumen_eleccion_y_prueba(ejecucion):
    datos = ejecucion["datos"]
    assert len(datos["resultados"]) == 13 * 3
    assert len(datos["resumen"]) == 13
    assert datos["configuracion"]["particiones"] == 3 and datos["configuracion"]["epocas"] == 1
    assert "region_plena" in datos["definiciones"] and "regla_eleccion" in datos["definiciones"]
    modelos = [m["configuracion"] for m in datos["prueba"]["modelos"]]
    assert modelos == [datos["eleccion"]["elegida"], "10x6"]
    assert sorted(datos["prueba"]["corridas"]) == sorted(ejecucion["prueba"])


def test_sin_corridas_de_prueba_en_las_particiones(ejecucion):
    for particion in ejecucion["datos"]["datos"]["particiones"]:
        assert not set(particion["evaluacion"]) & ejecucion["prueba"]
    for entrenamiento, evaluacion in ejecucion["llamadas"]:
        assert not entrenamiento & ejecucion["prueba"]  # la prueba nunca entrena


def test_prueba_una_vez_por_modelo_final_y_despues_de_elegir(ejecucion):
    orden = ejecucion["orden"]
    assert orden.count("evaluar_prueba") == 2
    assert orden.index("elegir") < orden.index("evaluar_prueba")
    assert orden.count("evaluar_cv") == 13 * 3
    assert all(o != "evaluar_cv" for o in orden[orden.index("elegir"):])


@pytest.mark.parametrize("extra", [["--particiones", "1"], ["--epocas", "0"]])
def test_argumentos_invalidos(con_sinteticas, tmp_path, extra, capsys):
    salida = tmp_path / "resultados"
    assert cli.main(["--origen", "sintetico", "--salida", str(salida), *extra]) == 1
    assert not salida.exists()
    assert "ERROR" in capsys.readouterr().err


def test_reparto_con_fuga(con_sinteticas, tmp_path, monkeypatch):
    def con_fuga(corridas, reparto):
        raise ErrorFuga(["R31 en dos conjuntos"])

    monkeypatch.setattr(cli, "verificar_reparto", con_fuga)
    salida = tmp_path / "resultados"
    assert ejecutar(salida) == 1
    assert not salida.exists()


def test_sin_corridas_usables(tmp_path, monkeypatch):
    corridas = construir_sinteticas_fnn()
    for c in corridas:
        c.estado = "corta"
    monkeypatch.setattr(cli, "cargar_corridas", lambda origen: corridas)
    salida = tmp_path / "resultados"
    assert ejecutar(salida) == 1
    assert not salida.exists()


def test_todas_las_configuraciones_fallidas(con_sinteticas, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(red, "entrenar", lambda corridas, conf, epocas, semilla: red.Estimador(conf, None, None, "fallido", 0.0))
    salida = tmp_path / "resultados"
    assert ejecutar(salida) == 1
    assert not salida.exists()
    assert "ninguna configuración" in capsys.readouterr().err


def test_sin_pytorch(tmp_path, monkeypatch):
    monkeypatch.setattr(cli, "_torch_disponible", lambda: False)
    salida = tmp_path / "resultados"
    assert ejecutar(salida) == 3
    assert not salida.exists()
