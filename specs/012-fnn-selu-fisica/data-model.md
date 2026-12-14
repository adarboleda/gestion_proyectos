# Data Model: Estimador Térmico FNN-SELU (`012-fnn-selu-fisica`)

## 1. Estructuras en Memoria (`src/estimador_termico/`)

### `EscaladorTermico` (`caracteristicas.py`)
- `media: np.ndarray` — vector `(D,)` de medias calculadas exclusivamente sobre `train`.
- `escala: np.ndarray` — vector `(D,)` de desviaciones estándar con piso `piso_std` (`1e-2` para entradas causales, `1e-6` para objetivos).
- `filas_ajuste: int` — cantidad de filas de entrenamiento empleadas.

### `MuestrasTermicas` (`entrenamiento.py`)
- `x: np.ndarray` — `(N_pasos, 130)` `float32` escaladas.
- `y_norm: np.ndarray` — `(N_pasos, 2)` `float32` normalizadas (en espacio `log` o `acotado`).
- `y_fisico_por_corrida: Dict[str, np.ndarray]` — por cada `corrida_id`, matriz `(300, 2)` en unidades físicas reales (`[DNBR, TPCT]`).
- `clases_por_corrida: Dict[str, str]` — mapeo `corrida_id -> clase`.

### `ResultadoEntrenamiento` (`entrenamiento.py`)
- `modelo: FNNSELUTermica` — red cargada con los mejores pesos según `val_mse`.
- `historial: List[Dict[str, float]]` — un diccionario por época:
  - `epoca: int`
  - `train_loss: float`
  - `train_mse: float`
  - `train_pinn: float`
  - `val_loss: float`
  - `val_mse: float`
  - `val_pinn: float`
  - `duracion_s: float`
- `mejor_epoca: int`
- `mejor_val_mse: float`
- `tiempos: Dict[str, float]` — `tiempo_total_s`, `tiempo_medio_epoca_s`, `tiempo_min_epoca_s`, `tiempo_max_epoca_s`, `epocas_ejecutadas`.
- `hardware: Dict[str, object]` — `dispositivo`, `cpu_nombre`, `nucleos_logicos`, `hilos_torch`, `so`, `python`, `torch`, `gpu`.

---

## 2. Artefactos Persistentes

### `modelo.pt`
Pesos `state_dict` del modelo PyTorch `FNNSELUTermica` en la mejor época.

### `modelo.json`
Configuración completa reproducible:
- `aviso`, `modo_dnbr`, `objetivos`, `variables_entrada`, `dimension_caracteristicas` (`130`)
- `dnbr_acotado`, `dnbr_piso_fisico`, `pct_piso_fisico`, `hiperparametros`, `semilla`
- `escalador_x` (`media`, `escala`, `filas_ajuste`) y `escalador_y` (`media`, `escala`, `filas_ajuste`)
- `mejor_epoca`, `mejor_val_mse`, `historial` (con `duracion_s` por época), `tiempos`, `hardware`
- `corridas` (`train`, `val`, `test`) y `version`

### `reporte.json`
Evaluación honesta en unidades físicas reales:
- `aviso`, `modo_dnbr`, `dnbr_region_critica` (`5.0`), `dnbr_piso_fisico` (`1.0`), `pct_piso_fisico` (`100.0`)
- `entrenamiento` (resumen de épocas, `mejor_epoca`, `mejor_val_mse`, `lambda_pinn`, `semilla`)
- `tiempos` y `hardware`
- `validacion` y `prueba` (cada uno con `DNBR`, `PCT`, `valores_negativos_dnbr`, `violaciones_piso_dnbr`, `por_clase`, `por_corrida`)
- `reparto` (`train`, `val`, `test` con número de corridas y muestras)

### `reporte.txt`
Reporte tabular legible con aviso consultivo, ficha de hardware, tiempos de entrenamiento, tabla de métricas de validación y prueba (incluyendo región `DNBR < 5.0` y conteo de negativos) y desglose por clase.
