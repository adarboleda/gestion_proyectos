# Data Model: Consola del Operador (`017-consola-operador-bilingue`)

## 1. Estructura de `datos_consola.json`

```json
{
  "aviso": {"es": "...", "en": "..."},
  "meta": {
    "umbral_confianza": 0.80,
    "dnbr_limite_alerta": 1.30,
    "pct_limite_alerta": 1204.0,
    "instantes_evento_s": [10, 30],
    "instante_norm_s": 60,
    "total_corridas": 13,
    "etapa2_disponible": true,
    "metodo_explicabilidad": "oclusion"
  },
  "i18n": {
    "es": {"brandTitle": "...", "...": "..."},
    "en": {"brandTitle": "...", "...": "..."},
    "eop": {
      "E-0": {"nombre_es": "...", "nombre_en": "...", "desc_es": "...", "desc_en": "..."},
      "...": {}
    },
    "sensores": {
      "P": {"es": "...", "en": "...", "unidad": "bar"},
      "...": {}
    }
  },
  "corridas": [
    {
      "id": "R19",
      "clase_real": "LOCAC",
      "familia_real": "LOCA",
      "area_cm2": 10,
      "t_inicio": 31.0,
      "t_disparo": 45.0,
      "atws": false,
      "tiempo": [0, 1, "...", 299],
      "etapa1": {
        "recomendacion": ["INCIERTO", "...", "LOCA"],
        "probabilidades": {"NORM": [...], "LOCA": [...], "TRANS": [...]}
      },
      "etapa2": {
        "recomendacion": ["NO_APLICA", "...", "LOCAC"],
        "probabilidades": {"LOCA": [...], "LOCAC": [...]}
      },
      "procedimiento": [["INCIERTO"], "...", ["E-1", "ES-1.2"]],
      "alertas": [{"tipo": "DNBR", "t_s": 46.0, "valor": 1.15}],
      "dnbr": {"estimado": [...], "real": [...]},
      "pct": {"estimado": [...], "real": [...]},
      "senales": {"P": [...], "LVPZ": [...], "PWNT": [...]},
      "explicaciones": [
        {
          "instante_s": 41,
          "local": {"metodo": "...", "diagnostico": "...", "sensores": [{"sensor": "P", "aporte": 0.21, "unidad": "bar", "frase_es": "...", "frase_en": "..."}]},
          "contrafactico": {"encontrado": true, "tipo_cambio": "cambio_procedimiento", "num_variables": 1, "variables": ["WCHG"], "alpha": 0.6, "procedimiento_contrafactual": [], "frase_es": "...", "frase_en": "..."}
        }
      ]
    }
  ]
}
```
