# Data Model: Explicaciones contrafácticas (`016-explicaciones-contrafacticas`)

## 1. Entidades en Memoria (`src/contrafacticos/`)

### `PerfilesClase` (`perfiles.py`)
- `familias: Tuple[str, ...]` — familias encontradas con muestras en `train` (`("NORM", "LOCA", "TRANS")`).
- `por_familia_escalado: Dict[str, np.ndarray]` — perfil medio `(30, 26)` en espacio z-score de Etapa 1.
- `por_familia_fisico: Dict[str, np.ndarray]` — perfil medio `(30, 26)` en unidades físicas reales.
- `conteo_corridas: Dict[str, int]` — número de corridas de entrenamiento por familia.
- `corridas_train: List[str]` — IDs de corridas de entrenamiento empleadas.

### `CambioVariable` (`motor.py`)
- `variable: str` — código del sensor (p. ej. `"P"`, `"LVCR"`, `"PWNT"`).
- `nombre: str` — nombre legible del catálogo (`"Presión del primario"`).
- `unidad: str` — unidad física (`"bar"`, `"°C"`, `"t/h"`, `"%"`, `"m"`, `""` si sin documentar).
- `valor_inicial_original: float` — primer paso de la ventana en el sensor original.
- `valor_final_original: float` — último paso de la ventana en el sensor original.
- `valor_final_contrafactual: float` — último paso tras aplicar interpolación `alpha`.
- `delta_final: float` — `valor_final_contrafactual - valor_final_original`.
- `direccion: str` — `"subir"`, `"bajar"` o `"mantener"`.

### `ResultadoContrafactual` (diccionario serializable retornado por `MotorContrafactico.explicar`)
- `encontrado: bool`
- `tipo_cambio: str` — `"cambio_procedimiento"`, `"abstencion"` o `"no_encontrado"`
- `familia_original: str` — `"NORM"`, `"LOCA"`, `"TRANS"` o `"INCIERTO"`
- `probabilidades_originales: Dict[str, float]`
- `procedimiento_original: List[str]`
- `familia_contrafactual: Optional[str]`
- `probabilidades_contrafactuales: Optional[Dict[str, float]]`
- `procedimiento_contrafactual: Optional[List[str]]`
- `atws_activo: bool`
- `num_variables: int` (`k`, `0` si no encontrado)
- `variables: List[str]`
- `alpha_necesario: Optional[float]`
- `cambios: List[Dict]` (lista de `CambioVariable`)
- `verificado: bool`
- `tiempo_ms: float`
- `narrativa: str`
- `aviso: str`

---

## 2. Artefactos de Salida (`contrafacticos.json`, `.txt`, `.csv`)

### `contrafacticos.json`
- `aviso`: aviso consultivo obligatorio.
- `configuracion`: `etapa1`, `max_variables`, `alpha_step`, `top_candidatas_combo`, `umbral`, `instantes_evento_s`, `instante_norm_s`, `semilla`.
- `perfiles_entrenamiento`: `conteo_corridas` y `corridas_train`.
- `resumen_prueba`:
  - `total_instantes`: total de diagnósticos evaluados en `test`.
  - `encontrados_total`: total con `encontrado == True`.
  - `encontrados_cambio_procedimiento`: conteo de cambios a otro procedimiento firme.
  - `encontrados_abstencion`: conteo de caídas a `INCIERTO`.
  - `no_encontrados`: conteo sin contrafactual dentro de `max_variables`.
  - `cobertura_total`: `encontrados_total / total_instantes`.
  - `cobertura_hasta_2_variables`: proporción resuelta con `k <= 2`.
  - `cobertura_con_mas_de_2_variables`: proporción resuelta con `k <= max_variables`.
  - `ganancia_mas_de_2_variables`: diferencia `cobertura_con_mas_de_2_variables - cobertura_hasta_2_variables`.
  - `resueltos_por_k`: diccionario `{"1": ..., "2": ..., "3": ..., ...}`.
  - `resueltos_solo_mas_de_2`: conteo resuelto estrictamente con `k >= 3`.
  - `latencia_ms`: `{"mediana": ..., "p95": ..., "maxima": ...}`.
- `resultados`: lista detallada por corrida e instante evaluado.

### `contrafacticos.csv`
Una fila por cada corrida e instante evaluado en `test`:
`corrida,clase_real,instante_s,familia_original,procedimiento_original,atws_activo,encontrado,tipo_cambio,num_variables,variables,alpha_necesario,familia_contrafactual,procedimiento_contrafactual,verificado,resuelto_hasta_k2`
