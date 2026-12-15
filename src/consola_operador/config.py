"""Constantes de configuración de la consola del operador bilingüe (017)."""

ETAPA1_POR_DEFECTO = "modelos/etapa1"
ETAPA2_POR_DEFECTO = "modelos/etapa2"
ESTIMADOR_POR_DEFECTO = "modelos/estimador_termico"
REGLA_POR_DEFECTO = "resultados_regla_atws"
SALIDA_POR_DEFECTO = "resultados_consola"

ARTEFACTOS = ("consola_operador.html", "datos_consola.json")

INSTANTES_EVENTO_S = (10, 30)
INSTANTE_NORM_S = 60
MAX_VARIABLES_CONTRAFACTICO = 5
SEMILLA = 42

SENALES_CONTEXTO = ("P", "LVPZ", "PWNT")
VELOCIDADES = (1, 2, 5, 10)

AVISO_ES = (
    "Sistema estrictamente consultivo: el operador valida y decide; el sistema no actúa sobre la planta ni "
    "reemplaza la lógica de protección o el cálculo del simulador."
)
AVISO_EN = (
    "Strictly advisory system: the operator validates and decides; the system does not act on the plant or "
    "replace protection logic or simulator calculations."
)
