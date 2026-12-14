"""Constantes de la explicabilidad local con SHAP y respaldo por oclusión (015)."""

# Sensores que se usan para medir fidelidad y acuerdo: 3 en la Etapa 1, 1 en la Etapa 2 (2 canales)
K_SENSORES = {"etapa1": 3, "etapa2": 1}
# Sensores que se listan en la Etapa 1 (hasta K_LISTA con aporte positivo de al menos APORTE_MIN)
K_LISTA = 3
APORTE_MIN = 0.01  # en probabilidad

# SHAP (KernelExplainer) y semilla de todos los cálculos aleatorios
NSAMPLES = 2048
SEMILLA = 42
SORTEOS_AZAR = 20
# El modelo trabaja en float32: la suma de aportes puede apartarse unas millonésimas de la probabilidad
TOL_ADITIVIDAD = 1e-4

# Instantes evaluados sobre las corridas de prueba
INSTANTES_S = (10, 30)  # segundos después del inicio del evento
INSTANTE_NORM_S = 60  # instante fijo en las corridas NORM

# Un cambio cuenta como relevante si supera RUIDO_MULT veces el ruido documentado del sensor
RUIDO_MULT = 3

METODOS = ("auto", "shap", "oclusion", "ambos")

# Pares de sensores redundantes de los lazos A y B
PARES_REDUNDANTES = (
    ("THA", "THB"), ("TCA", "TCB"), ("WRCA", "WRCB"), ("PSGA", "PSGB"),
    ("NSGA", "NSGB"), ("WFWA", "WFWB"), ("WSTA", "WSTB"),
)

# Motivos del cambio de método (se registran en cada explicación)
MOTIVO_SIN_SHAP = "SHAP no disponible"
MOTIVO_ERROR_SHAP = "SHAP falló: {error}"
MOTIVO_ADITIVIDAD = "aditividad no cumplida"

ETAPA1_POR_DEFECTO = "modelos/etapa1"
ETAPA2_POR_DEFECTO = "modelos/etapa2"
SALIDA_POR_DEFECTO = "resultados_explicabilidad"
ARTEFACTOS = (
    "explicaciones.csv", "resumen_sensores.csv", "fidelidad.csv", "acuerdo.csv",
    "explicabilidad.json", "reporte.txt", "tiempos.csv",
)

AVISO = "Recomendación consultiva: el operador valida y decide; el sistema no actúa sobre la planta."
AVISO_LIMITE = (
    "Los sensores señalados explican la decisión del modelo, no la causa física del evento; "
    "no sustituyen la lógica de protección ni la regla de ATWS."
)
AVISO_REPORTE = "Explicación consultiva: describe la decisión del modelo; el operador decide."
