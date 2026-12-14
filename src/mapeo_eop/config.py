"""Tabla EOP fija y umbrales térmicos de la recomendación consultiva (KAN-32).

PROPUESTA pendiente de validación con la experta: los umbrales y la tabla no están
validados todavía. Cambiarlos aquí y volver a medir; no hay nada aprendido.
"""

AVISO = "Recomendación consultiva: el operador valida y decide; el sistema no actúa sobre la planta."

# Límites térmicos propuestos (validar con la experta; KAN-37 pide acordarlos).
DNBR_LIMITE = 1.30  # alerta si DNBR < DNBR_LIMITE
PCT_LIMITE = 1204.0  # alerta si PCT > PCT_LIMITE (°C)

FAMILIAS = ("NORM", "LOCA", "TRANS", "INCIERTO")

# Diagnóstico → procedimiento. Clave: (familia, posible ATWS según la regla).
TABLA_EOP = {
    ("NORM", False): [],
    ("LOCA", False): ["E-1", "ES-1.2"],
    ("TRANS", True): ["FR-S.1"],
    ("TRANS", False): ["E-0"],
    ("INCIERTO", False): [],
}
