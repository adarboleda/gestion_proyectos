"""Constantes de la búsqueda del tamaño de la FNN-SELU (012): cuadrícula, referencia, región y entrenamiento."""
from dataclasses import dataclass
from typing import List, Sequence

from preparacion_pwr3l.config import VARIABLES_ENTRADA

ANCHOS = (32, 64, 128, 256)
PROFUNDIDADES = (3, 5, 6)
REFERENCIA = (10, 6)  # Qi Lu et al.: 6 capas ocultas; la tarea fija 10 neuronas por capa
PARTICIONES = 5
UMBRAL_PLENA = 0.98  # PWNT ≥ 98 % del valor inicial de la corrida
LIMITES_DNBR = (1.0, 5.0)
EPOCAS = 20
TASA_APRENDIZAJE = 3e-4
LOTE = 256
DESV_MIN_X = 1e-2
DESV_MIN_Y = 1e-6
RECORTE_X = 10.0
ESTADISTICAS = ("delta", "media", "maximo", "minimo", "desviacion")
N_ENTRADAS = len(VARIABLES_ENTRADA) * len(ESTADISTICAS)  # 26 × 5 = 130
OBJETIVOS = ("dnbr", "pct")
N_SALIDAS = len(OBJETIVOS)
REGIONES = ("plena", "global")
PARTICION_FINAL = 99  # índice de partición para la semilla del entrenamiento final

SALIDA_POR_DEFECTO = "resultados_busqueda_fnn"
ARCHIVO_JSON = "busqueda.json"
ARCHIVO_PARTICIONES = "particiones.csv"
ARCHIVO_RESUMEN = "resumen.csv"
ARCHIVO_PRUEBA = "prueba.csv"
ARCHIVO_REPORTE = "reporte.txt"

AVISO = (
    "AVISO: análisis consultivo para elegir el tamaño de un estimador del margen térmico. "
    "No es una herramienta de operación ni sustituye los sistemas de protección de la planta."
)


def contar_parametros(ancho: int, profundidad: int, entradas: int = N_ENTRADAS, salidas: int = N_SALIDAS) -> int:
    """Pesos y sesgos de `profundidad` capas ocultas de `ancho` neuronas y una salida lineal."""
    total = entradas * ancho + ancho
    total += (profundidad - 1) * (ancho * ancho + ancho)
    return total + ancho * salidas + salidas


@dataclass(frozen=True)
class Configuracion:
    ancho: int
    profundidad: int
    referencia: bool = False

    @property
    def nombre(self) -> str:
        return f"{self.ancho}x{self.profundidad}"

    @property
    def parametros(self) -> int:
        return contar_parametros(self.ancho, self.profundidad)


def configuraciones(anchos: Sequence[int] = ANCHOS, profundidades: Sequence[int] = PROFUNDIDADES,
                    referencia=REFERENCIA) -> List[Configuracion]:
    """Las de la cuadrícula por ancho y profundidad crecientes, y la referencia al final."""
    lista = [Configuracion(a, p) for a in sorted(anchos) for p in sorted(profundidades)]
    return lista + [Configuracion(referencia[0], referencia[1], referencia=True)]
