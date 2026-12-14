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


# --- US3: tablas CSV, reproducibilidad y publicación atómica (FR-011, FR-012) ----------------------

ARCHIVOS = {"busqueda.json", "particiones.csv", "resumen.csv", "prueba.csv", "reporte.txt"}


def _filas(ruta, sin=()):
    import csv
    import io

    lineas = ruta.read_text(encoding="utf-8").splitlines(keepends=True)
    assert lineas[0].startswith("# aviso: ")
    return [{k: v for k, v in fila.items() if k not in sin} for fila in csv.DictReader(io.StringIO("".join(lineas[1:])))]


def test_publica_los_cinco_archivos(ejecucion):
    assert {p.name for p in ejecucion["salida"].iterdir()} == ARCHIVOS
    assert len(_filas(ejecucion["salida"] / "particiones.csv")) == 13 * 3
    assert len(_filas(ejecucion["salida"] / "resumen.csv")) == 13
    assert len(_filas(ejecucion["salida"] / "prueba.csv")) == 2


def test_dos_ejecuciones_identicas(ejecucion, con_sinteticas, tmp_path):
    salida = tmp_path / "otra"
    assert ejecutar(salida) == 0
    primera, segunda = ejecucion["salida"], salida
    assert _filas(primera / "particiones.csv", sin={"segundos"}) == _filas(segunda / "particiones.csv", sin={"segundos"})
    for nombre in ("resumen.csv", "prueba.csv"):
        assert (primera / nombre).read_text(encoding="utf-8") == (segunda / nombre).read_text(encoding="utf-8")


def _archivos_de(ejecucion):
    return {p.name: p.read_text(encoding="utf-8") for p in ejecucion["salida"].iterdir()}


def test_fallo_al_escribir_no_deja_salida_a_medias(ejecucion, tmp_path, monkeypatch):
    import pathlib

    salida = tmp_path / "resultados"
    salida.mkdir()
    (salida / "resumen.csv").write_text("anterior\n", encoding="utf-8")
    archivos = _archivos_de(ejecucion)
    monkeypatch.setattr(cli, "buscar", lambda *a, **k: (archivos, None, archivos["reporte.txt"]))
    original = pathlib.Path.write_text

    def falla_en_prueba(self, *args, **kwargs):
        if self.name == "prueba.csv":
            raise OSError("disco lleno")
        return original(self, *args, **kwargs)

    monkeypatch.setattr(pathlib.Path, "write_text", falla_en_prueba)
    assert ejecutar(salida) == 1
    monkeypatch.setattr(pathlib.Path, "write_text", original)
    assert {p.name for p in salida.iterdir()} == {"resumen.csv"}
    assert (salida / "resumen.csv").read_text(encoding="utf-8") == "anterior\n"


def test_reemplazo_sin_tocar_otros_archivos(ejecucion, tmp_path, monkeypatch):
    salida = tmp_path / "resultados"
    salida.mkdir()
    (salida / "notas.txt").write_text("mías\n", encoding="utf-8")
    archivos = _archivos_de(ejecucion)
    monkeypatch.setattr(cli, "buscar", lambda *a, **k: (archivos, None, archivos["reporte.txt"]))
    assert ejecutar(salida) == 0
    assert {p.name for p in salida.iterdir()} == ARCHIVOS | {"notas.txt"}
    assert (salida / "notas.txt").read_text(encoding="utf-8") == "mías\n"
