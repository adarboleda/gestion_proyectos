"""Constantes del motor de explicaciones contrafácticas sobre PWR 3L (016)."""

ETAPA1_POR_DEFECTO = "modelos/etapa1"
REGLA_POR_DEFECTO = "resultados_regla_atws"
SALIDA_POR_DEFECTO = "resultados_contrafacticos"
ARTEFACTOS = ("contrafacticos.json", "contrafacticos.txt", "contrafacticos.csv")

# Parámetros de búsqueda de contrafácticos (soporta combinaciones k > 2)
MAX_VARIABLES_DEFECTO = 5
TOP_CANDIDATAS_COMBO_DEFECTO = 6
ALPHA_STEP_DEFECTO = 0.10
TOL_DELTA_RELATIVA = 1e-6

# Instantes fijos de evaluación en prueba (alineados con 015-explicabilidad-shap)
INSTANTES_EVENTO_S = (10, 30)
INSTANTE_NORM_S = 60
SEMILLA = 42

AVISO = (
    "Recomendación consultiva: el operador valida y decide; el sistema no actúa sobre la planta. "
    "El contrafactual indica qué tendría que cambiar en los sensores según el modelo para sugerir otro "
    "procedimiento EOP; no constituye una orden operativa ni reemplaza las reglas de protección."
)
AVISO_ATWS = (
    "Nota ATWS: la regla determinista de ATWS (FR-S.1) opera en paralelo sobre el disparo y flujo "
    "neutrónico; este contrafactual evalúa únicamente la recomendación de la red neuronal de Etapa 1."
)
