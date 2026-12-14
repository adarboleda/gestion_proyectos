"""Validación cruzada de varias configuraciones con las mismas particiones (US1, FR-002, FR-005, FR-007)."""
import pytest

pytest.importorskip("torch")

from busqueda_fnn.busqueda import validacion_cruzada  # noqa: E402
from busqueda_fnn.caracteristicas import plena_potencia  # noqa: E402
from busqueda_fnn.config import Configuracion  # noqa: E402
from busqueda_fnn.particiones import formar_particiones, grupos_sin_prueba  # noqa: E402
from preparacion_pwr3l.grupos import formar_grupos  # noqa: E402
from preparacion_pwr3l.particion import repartir  # noqa: E402


def _ejecutar(corridas):
    reparto = repartir(formar_grupos(corridas), 42)
    particiones = formar_particiones(grupos_sin_prueba(reparto), 3, 42)
    por_id = {c.id: c for c in corridas}
    configuraciones = [Configuracion(8, 3), Configuracion(10, 6, referencia=True)]
    return particiones, por_id, validacion_cruzada(por_id, particiones, configuraciones, epocas=1, semilla=42)


def test_un_resultado_por_configuracion_y_particion(sinteticas_fnn):
    particiones, por_id, resultados = _ejecutar(sinteticas_fnn)
    assert [(r.configuracion.nombre, r.particion) for r in resultados] == [
        (n, i) for n in ("8x3", "10x6") for i in range(3)]
    for r in resultados:
        assert r.estado == "completado"
        evaluadas = particiones[r.particion].evaluacion
        assert r.filas["global"] == 300 * len(evaluadas)
        assert r.filas["plena"] == sum(int(plena_potencia(por_id[rid]).sum()) for rid in evaluadas)
        assert set(r.metricas) == {"plena", "global"}
        assert r.error_combinado["plena"] > 0 and r.error_combinado["global"] > 0
        assert r.segundos >= 0


def test_reproducible(sinteticas_fnn):
    _, _, a = _ejecutar(sinteticas_fnn)
    _, _, b = _ejecutar(sinteticas_fnn)
    assert [r.metricas for r in a] == [r.metricas for r in b]
