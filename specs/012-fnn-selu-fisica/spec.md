# Feature Specification: Entrenar la FNN-SELU con penalización física

**Feature Branch**: `012-fnn-selu-fisica`  
**Created**: 2026-12-05  
**Status**: Draft  
**Input**: User description: "Entrenar la FNN-SELU con penalización física. Entrenar el estimador de DNBR y PCT. Predecir log(DNBR) o un DNBR acotado, para que el error a plena potencia pese en el entrenamiento y no aparezcan valores negativos. Registrar tiempo por época y hardware."

---

## Clarifications

### Session 2026-12-05

- Q1: ¿Sobre qué dominio de planta se entrena y evalúa este estimador térmico?  
  → A1: Exclusivamente sobre **PWR 3L** (`preparacion_pwr3l`, 26 variables de entrada medibles y objetivos `DNBR` y `TPCT` a 1 s de paso), respetando el Principio IV de la Constitución que prohíbe mezclar datos de plantas distintas (NPPAD y PWR 3L).
- Q2: ¿Qué modo de representación de DNBR se usa por defecto entre `log(DNBR)` y `DNBR` acotado?  
  → A2: El modo por defecto es `log` (predice `log(DNBR)` normalizado e invierte mediante `exp`), preservando todo el rango físico y ponderando proporcionalmente el error a plena potencia (`DNBR ≈ 2.29`) sin jamás producir valores negativos. Además se soporta `--modo-dnbr acotado` (`[1.0, 5.0]`, alineado con `thermal_pwr3l.py`) para comparación experimental.
- Q3: ¿Cómo se formula la penalización física (PINN loss) y qué pisos físicos aplica?  
  → A3: `L_total = MSE(pred_norm, target_norm) + lambda_pinn * L_pinn`, con `lambda_pinn = 0.1` por defecto y `L_pinn = mean(relu(1.0 - dnbr_fisico)) + 0.01 * mean(relu(100.0 - pct_fisico))` en unidades físicas reales desnormalizadas (`DNBR_PISO_FISICO = 1.0`, `PCT_PISO_FISICO = 100.0 °C`).
- Q4: ¿Qué criterio guía la parada anticipada (`early stopping`) y selección del mejor modelo?  
  → A4: Se selecciona por el menor `val_mse` puro (sin sumar `val_pinn`), evitando que fluctuaciones puntuales del término PINN en validación desplacen el checkpoint con mejor ajuste regresivo real.

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Construcción causal de características y reparto sin fuga sobre PWR 3L (Priority: P1)

Un ingeniero de seguridad nuclear entrena el estimador térmico sobre el dominio PWR 3L (26 variables medibles en sala de control a 1 s de muestreo) utilizando exclusivamente información causal (instante actual y pasado `[0..t]`) y respetando el reparto completo por grupos pareados (LOCA/LOCAC de misma severidad y gemelos ATWS/TRIP_OK) para evitar toda fuga de información entre entrenamiento, validación y prueba.

**Why this priority**: Sin causalidad estricta y partición sin fuga (Principios II y IV de la Constitución), cualquier métrica sobre márgenes térmicos quedaría invalidada.

**Independent Test**: Verificar que la extracción de características produce 130 dimensiones causales (26 relativas al instante inicial más media, máximo, mínimo y desviación estándar acumulados hasta `t`), que modificar pasos futuros `> t` no altera el vector en `t` y que el escalador se ajusta únicamente con entrenamiento.

**Acceptance Scenarios**:
1. **Given** una corrida de PWR 3L de longitud `T` con 26 variables de entrada, **When** se extraen las características causales, **Then** se obtiene un arreglo `(T, 130)` donde el instante `t` es invariante ante cambios en cualquier paso `> t`.
2. **Given** el conjunto de corridas de PWR 3L, **When** se preparan entrenamiento, validación y prueba, **Then** ningún grupo pareado se comparte entre particiones y los escaladores de entrada y objetivo se ajustan exclusivamente sobre entrenamiento.

---

### User Story 2 - Entrenamiento de FNN-SELU con transformación de DNBR y penalización física sin valores negativos (Priority: P1)

Un desarrollador del sistema consultivo necesita entrenar una red prealimentada FNN-SELU (7 capas totales con inicialización LeCun normal) que estime simultáneamente **DNBR** y **PCT** (`TPCT`). Dado que en PWR 3L el DNBR abarca desde valores críticos cercanos a `1.65` a plena potencia hasta más de `11000` tras el disparo del reactor, el entrenamiento debe predecir `log(DNBR)` (por defecto) o un `DNBR` acotado en `[1.0, 5.0]` e incorporar una penalización física (PINN loss) para que el error a plena potencia pese adecuadamente y jamás aparezcan predicciones negativas.

**Why this priority**: En espacio lineal crudo, un error de 10 puntos en DNBR post-scram (donde DNBR > 500) dominaría sobre un error crítico de 1.0 a plena potencia (DNBR ≈ 2.29), y una regresión lineal desprotegida podría emitir valores físicos imposibles (`DNBR <= 0`).

**Independent Test**: Entrenar la red con ambos modos (`log` y `acotado`), comprobar que la pérdida combina MSE normalizado y penalización física por debajo de los pisos físicos (`DNBR < 1.0` y `PCT < 100.0 °C`), que el early stopping selecciona la mejor época según `val_mse` puro, y que todas las predicciones invertidas a escala física cumplen `DNBR > 0`.

**Acceptance Scenarios**:
1. **Given** un entrenamiento en modo `log` o `acotado`, **When** se evalúa o se invierte cualquier salida de la red a unidades físicas, **Then** el conteo de valores negativos de `DNBR` es exactamente `0`.
2. **Given** una predicción cuyo `DNBR` físico cae por debajo de `1.0` o `PCT` por debajo de `100.0 °C`, **When** se evalúa la función de pérdida física con `lambda_pinn > 0`, **Then** el término PINN devuelve una penalización estrictamente positiva.
3. **Given** la misma semilla aleatoria, **When** se entrena dos veces sobre los mismos datos, **Then** los pesos finales, la mejor época y el historial son idénticos.

---

### User Story 3 - Registro de tiempo por época y hardware de ejecución (Priority: P1)

Un auditor de reproducibilidad y rendimiento necesita que cada ejecución de entrenamiento mida y registre el tiempo invertido en cada época (`duracion_s`), el resumen de tiempos totales/medios/mínimos/máximos y los detalles completos del hardware y entorno de software empleados (`dispositivo`, CPU, núcleos, hilos de PyTorch, GPU si existiera, sistema operativo y versiones).

**Why this priority**: Permite comparar objetivamente tiempos de cómputo en distintos equipos y auditar el cumplimiento de los requisitos de eficiencia en CPU.

**Independent Test**: Inspeccionar los archivos `modelo.json` y `reporte.json` generados tras entrenar y comprobar que cada entrada del historial contiene `duracion_s >= 0` y existe la sección `hardware` con todos los campos definidos.

**Acceptance Scenarios**:
1. **Given** un entrenamiento ejecutado por `N` épocas, **When** finaliza, **Then** cada registro del historial incluye `duracion_s` en segundos y el resumen contiene `tiempo_total_s`, `tiempo_medio_epoca_s`, `tiempo_min_epoca_s` y `tiempo_max_epoca_s`.
2. **Given** la ejecución del comando de entrenamiento, **When** se escriben los metadatos del modelo y del reporte, **Then** incluyen `dispositivo`, `cpu_nombre`, `nucleos_logicos`, `hilos_torch`, `so`, `python`, `torch` y `gpu`.

---

### User Story 4 - Evaluación en región de plena potencia, inferencia consultiva y CLI (Priority: P2)

Un operador o investigador ejecuta el comando `entrenar-estimador-termico` para entrenar el modelo, evaluar su precisión en validación y prueba (incluyendo específicamente la región de plena potencia / crítica `DNBR < 5.0`, errores sobre mínimo de DNBR y máximo de PCT por corrida y desglose por clase), guardar atómicamente los artefactos y cargar luego el modelo para inferencia consultiva en tiempo real.

**Why this priority**: Consolida entrenamiento, evaluación transparente y consumo consultivo en una única interfaz reproducible.

**Independent Test**: Ejecutar `entrenar-estimador-termico` verificando código de salida `0`, publicación atómica de `modelo.pt`, `modelo.json`, `reporte.json` y `reporte.txt`, presencia del aviso consultivo obligatorio, y predicción válida al recargar con `cargar()`.

**Acceptance Scenarios**:
1. **Given** datos válidos de PWR 3L, **When** se ejecuta `entrenar-estimador-termico --modo-dnbr log`, **Then** se publican atómicamente los 4 artefactos y se reportan MAE, RMSE, R², errores en región `DNBR < 5.0` y 0 valores negativos.
2. **Given** un entorno sin PyTorch o datos inválidos, **When** se invoca la CLI, **Then** retorna código `3` (sin PyTorch) o `1` (error de datos/escritura) con mensaje claro en `stderr`.

---

### Edge Cases

- Si la desviación estándar de una característica en entrenamiento es casi nula (`< 1e-2`), se aplica un piso mínimo en el escalador de entrada para evitar explosiones numéricas en la normalización.
- Si el `DNBR` en los datos brutos contiene un valor muy cercano a cero (`< 1e-6`), se aplica un piso `DNBR_EPS = 1e-6` antes de aplicar `log` para prevenir `-inf` o `NaN`.
- Si durante el entrenamiento en modo `log` el exponente predicho supera `DNBR_LOG_MAX = 12.0`, se acota antes de calcular `exp()` para evitar desbordamientos en punto flotante durante la penalización PINN o la inversión física.
- Si un conjunto de evaluación o clase no contiene puntos en la región crítica (`DNBR < 5.0`), las métricas de esa región reportan `null` sin lanzar división por cero ni alterar las métricas globales.
- Si solo hay una corrida en un grupo o un conjunto sin varianza suficiente en el target para calcular `R²`, se maneja con seguridad numérica sin generar `NaN` no serializables en JSON.

---

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: El sistema MUST operar exclusivamente sobre el dominio PWR 3L (26 variables de entrada medibles en sala de control y objetivos `DNBR` y `TPCT`), sin mezclar datos de NPPAD ni modificar `src/` ajenos.
- **FR-002**: El sistema MUST extraer 130 características estrictamente causales por instante `t` (las 26 variables relativas a `x[0]` más media, máximo, mínimo y desviación estándar acumulados en `[0..t]`), sin acceso a pasos futuros.
- **FR-003**: El sistema MUST reutilizar el reparto sin fuga por grupos pareados y gemelos ATWS (`preparacion_pwr3l`) y ajustar los escaladores de entrada y objetivo exclusivamente sobre el conjunto de entrenamiento.
- **FR-004**: El sistema MUST implementar la arquitectura `FNNSELUTermica` de 7 capas (6 capas ocultas `[256, 256, 128, 128, 64, 64]` con activación `SELU`, `AlphaDropout` configurable y capa lineal de salida de 2 unidades) inicializada con distribución LeCun normal (`std = sqrt(1 / fan_in)`).
- **FR-005**: El sistema MUST soportar dos modos de predicción para DNBR (`--modo-dnbr`):
  - `log` (por defecto): predice `log(DNBR)` normalizado e invierte mediante `exp()` acotada superiormente por estabilidad numérica.
  - `acotado`: acota el DNBR objetivo a `[1.0, 5.0]` e invierte acotando a `[1.0, 5.0]`.
- **FR-006**: En ambos modos (`log` y `acotado`), toda predicción física de `DNBR` devuelta tras la inversión MUST ser estrictamente positiva (`valores_negativos == 0`).
- **FR-007**: El entrenamiento MUST optimizar `L_total = MSE(pred_norm, target_norm) + lambda_pinn * L_pinn`, donde `L_pinn` penaliza predicciones físicas por debajo de los pisos `DNBR < 1.0` y `PCT < 100.0 °C`.
- **FR-008**: La selección del mejor checkpoint y la parada anticipada (`early stopping`) MUST basarse en el `val_mse` puro sin el término de penalización física.
- **FR-009**: El entrenamiento MUST ser reproducible dada una semilla fija (por defecto `42`) y algoritmos deterministas de PyTorch.
- **FR-010**: El sistema MUST medir y registrar la duración en segundos (`duracion_s`) de cada época, las estadísticas agregadas de tiempo (`tiempo_total_s`, `tiempo_medio_epoca_s`, `tiempo_min_epoca_s`, `tiempo_max_epoca_s`) y la información del hardware (`dispositivo`, `cpu_nombre`, `nucleos_logicos`, `hilos_torch`, `so`, `python`, `torch`, `gpu`).
- **FR-011**: El sistema MUST evaluar validación y prueba en unidades físicas reales reportando MAE, RMSE, R², sesgo, error en región crítica (`DNBR < 5.0`), error en DNBR mínimo y PCT máxima por corrida, conteo de valores negativos y tasa de violaciones físicas, además del desglose por clase.
- **FR-012**: El sistema MUST proveer una API de carga e inferencia consultiva (`EstimadorTermico`, `cargar(ruta)`) que incluya de forma visible el aviso consultivo y declare que no sustituye al cálculo termohidráulico del simulador.
- **FR-013**: El sistema MUST exponer el comando de consola `entrenar-estimador-termico` con publicación atómica de `modelo.pt`, `modelo.json`, `reporte.json` y `reporte.txt` y códigos de salida `0`, `1` y `3`.
- **FR-014**: El sistema MUST incluir una suite completa de pruebas unitarias y de integración en `tests/estimador_termico/` sin romper ni alterar las pruebas ni paquetes existentes.

### Key Entities

- **Características Causales**: Tensor `(T, 130)` con diferencias respecto a `t=0` y cuatro estadísticos acumulados hasta `t`.
- **Modo DNBR**: Estrategia de transformación (`log` o `acotado`) aplicada al objetivo `DNBR` antes de la normalización estándar e invertida tras la inferencia.
- **Pérdida PINN**: Término diferenciable en unidades físicas reales que penaliza predicciones debajo de `DNBR = 1.0` o `PCT = 100.0 °C`.
- **Registro de Tiempos y Hardware**: Metadatos de ejecución por época y capacidades de cómputo guardados en `modelo.json` y `reporte.json`.

---

## Success Criteria *(mandatory)*

- **SC-001**: `0` valores negativos de `DNBR` predichos en validación y prueba en ambos modos (`log` y `acotado`).
- **SC-002**: Error en región de plena potencia (`DNBR < 5.0`) y error global en `PCT` reportados honestamente para validación y prueba sin fuga de datos.
- **SC-003**: Tiempo por época (`duracion_s`) y ficha completa de hardware presentes en `modelo.json` y `reporte.json`.
- **SC-004**: Dos ejecuciones con la misma semilla producen pesos idénticos y métricas numéricas reproducibles.
- **SC-005**: Ejecución completa sobre el dataset real PWR 3L en CPU en menos de 10 minutos, manteniendo intactos el resto de paquetes de `src/` y la suite global en verde.
