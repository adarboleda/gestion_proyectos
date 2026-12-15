"""Constantes de la evaluación integrada de la Fase 4 (016)."""
from clasificador_etapa1.config import PRIMEROS_S, TAU_MIN_S, UMBRAL
from explicabilidad.config import AVISO, AVISO_LIMITE, INSTANTE_NORM_S, INSTANTES_S
from tiempo_deteccion.config import META_ATWS_S, META_DIAGNOSTICO_S

SEMILLA = 42
MODELOS_POR_DEFECTO = "modelos"
SALIDA_POR_DEFECTO = "resultados_evaluacion_fase4"

ARTEFACTOS = (
    "linea_tiempo.csv", "explicaciones.csv", "explicaciones.json", "resumen_familias.csv",
    "alertas.csv", "resumen.json", "reporte.txt", "tiempos.csv",
)

# Estado de la regla de ATWS en un segundo (causal, research §4)
SIN_DEMANDA = "sin demanda"
EN_ESPERA = "en espera"
POSIBLE_ATWS = "posible ATWS"
SIN_ATWS = "sin ATWS"

# Diagnóstico de la Etapa 1 en un segundo
INCIERTO = "INCIERTO"
SIN_DIAGNOSTICO = "SIN_DIAGNOSTICO"  # segundos 0 a TAU_MIN_S - 1: aún no hay ventana
NO_APLICA = "NO_APLICA"

# Posición del segundo respecto de la falla
SIN_FALLA = "sin_falla"  # corrida NORM
ANTES_FALLA = "antes_falla"
DESDE_FALLA = "desde_falla"
SIN_REFERENCIA = "sin_referencia"  # corrida de evento con falla incierta
FASES = (SIN_FALLA, ANTES_FALLA, DESDE_FALLA, SIN_REFERENCIA)

# Resultado del procedimiento frente al esperado para la clase real
COINCIDE = "coincide"
NINGUNO = "ninguno"
DISTINTO = "distinto"

NINGUN_PROCEDIMIENTO = "ninguno"
DECIMALES = 6

COLUMNAS_LINEA = (
    "corrida", "clase_real", "familia_real", "segundo", "desde_inicio_s", "fase", "familia_real_t",
    "p_NORM", "p_LOCA", "p_TRANS", "diagnostico", "confirmada", "rama", "p_rama_LOCA", "p_rama_LOCAC",
    "decision_atws", "procedimiento", "revision_humana", "conflicto_atws", "procedimiento_esperado",
    "resultado_procedimiento", "dnbr_est", "pct_est", "dnbr_real", "pct_real", "alerta_est", "alerta_real",
    "alertas_acumuladas", "explicado", "aviso",
)
