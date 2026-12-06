"""Configuración de la medición de latencia extremo a extremo del ciclo PWR 3L (KAN-31)."""

from clasificador_etapa1.config import AVISO, TAU_MIN_S  # noqa: F401  (reexportados)

PERCENTILES = (50, 95, 99)

# Etapas del ciclo en orden. «normalizacion_y_estimacion» incluye el escalado de las
# características y la red FNN-SELU con la inversión de los objetivos. La normalización
# de la Etapa 1 está dentro de «diagnostico_etapa1», porque su modelo la aplica internamente.
ETAPAS = (
    "diagnostico_etapa1",
    "diagnostico_etapa2",
    "estadisticos_causales",
    "normalizacion_y_estimacion",
)
# «diagnostico_etapa2» es lo que cuesta en el flujo real (la Etapa 2 solo se ejecuta si la
# Etapa 1 recomienda LOCA). Como ese camino casi nunca se activa, se mide también el peor caso
# forzando LOCA en cada instante; ese tiempo no entra en el total del flujo real.
ETAPA_PEOR_CASO = "diagnostico_etapa2_peor_caso"
ETAPAS_CON_PEOR_CASO = ETAPAS + (ETAPA_PEOR_CASO,)
