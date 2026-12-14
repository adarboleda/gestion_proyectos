"""Constantes del estimador térmico FNN-SELU con penalización física (012)."""

# Nombres canónicos de salida (en PWR 3L el target PCT corresponde a la columna TPCT)
OBJETIVOS = ("DNBR", "PCT")
COLUMNAS_OBJETIVO_PWR3L = ("DNBR", "TPCT")

# Modos soportados para la representación de DNBR
MODOS_DNBR = ("log", "acotado")
MODO_DNBR_DEFECTO = "log"

# Cotas y pisos físicos
DNBR_ACOTADO = (1.0, 5.0)
DNBR_PISO_FISICO = 1.0
DNBR_EPS = 1e-6
DNBR_LOG_MIN = -20.0
DNBR_LOG_MAX = 12.0
PCT_PISO_FISICO = 100.0
PESO_PINN_PCT = 0.01

# Región térmica crítica / de plena potencia donde interesa el margen DNBR
DNBR_REGION_CRITICA = 5.0

# Piso numérico para desviaciones estándar en escaladores
PISO_STD_ENTRADA = 1e-2
PISO_STD_OBJETIVO = 1e-6

# Arquitectura FNN-SELU (7 capas totales: 6 ocultas + salida lineal)
CAPAS_OCULTAS = (256, 256, 128, 128, 64, 64)

HIPERPARAMETROS = {
    "capas_ocultas": list(CAPAS_OCULTAS),
    "dropout": 0.0,
    "lr": 3e-4,
    "weight_decay": 1e-4,
    "lote": 256,
    "epocas": 40,
    "paciencia": 10,
    "lambda_pinn": 0.1,
}
SEMILLA = 42

SALIDA_POR_DEFECTO = "modelos/estimador_termico"
ARTEFACTOS = ("modelo.pt", "modelo.json", "reporte.json", "reporte.txt")

AVISO = (
    "Estimación térmica consultiva: recomienda al operador y no sustituye "
    "el cálculo termohidráulico del simulador ni actúa sobre la planta."
)
