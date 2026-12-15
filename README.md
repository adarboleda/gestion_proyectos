# gestion_proyectos

Proyecto configurado con [GitHub Spec Kit](https://github.com/github/spec-kit) para trabajar con **Desarrollo Guiado por Especificaciones** (Spec-Driven Development) usando Claude Code.

La idea es simple: **primero se define QUÉ se quiere y POR QUÉ, después CÓMO, y al final se programa.**

---

## Orden de uso (paso a paso)

Escribe estos comandos en el chat de Claude Code, **en este orden**:

| # | Comando | ¿Obligatorio? | Qué hace | Qué genera |
|---|---------|---------------|----------|------------|
| 1 | `/speckit-constitution` | Sí (una sola vez) | Define los principios y reglas del proyecto (calidad, pruebas, estilo, etc.) | `.specify/memory/constitution.md` |
| 2 | `/speckit-specify` | Sí | Describe la funcionalidad: **qué** quieres y **por qué** (sin hablar de tecnología) | `specs/001-nombre/spec.md` |
| 3 | `/speckit-clarify` | Opcional (recomendado) | Te hace hasta 5 preguntas para aclarar lo que quedó ambiguo en la especificación | Actualiza `spec.md` |
| 4 | `/speckit-plan` | Sí | Define el **cómo**: tecnologías, arquitectura, modelo de datos | `plan.md`, `research.md`, `data-model.md`, etc. |
| 5 | `/speckit-checklist` | Opcional | Crea una lista de verificación para revisar que los requisitos estén completos y claros | `checklists/*.md` |
| 6 | `/speckit-tasks` | Sí | Divide el plan en tareas pequeñas y ordenadas | `tasks.md` |
| 7 | `/speckit-analyze` | Opcional (recomendado) | Revisa que spec, plan y tareas sean coherentes entre sí (no modifica nada) | Reporte en el chat |
| 8 | `/speckit-implement` | Sí | Ejecuta las tareas de `tasks.md` y escribe el código | Código del proyecto |
| 9 | `/speckit-converge` | Opcional | Compara el código con la spec y agrega a `tasks.md` lo que faltó construir | Actualiza `tasks.md` |

> **Resumen rápido:** `constitution` → `specify` → `clarify` → `plan` → `tasks` → `analyze` → `implement`

---

## Ejemplos

**1. Constitución** (solo la primera vez):
```
/speckit-constitution El código debe ser simple y legible, toda funcionalidad debe tener pruebas, la interfaz debe estar en español.
```

**2. Especificación** (enfócate en el qué y el por qué, NO en la tecnología):
```
/speckit-specify Quiero una aplicación para gestionar proyectos donde pueda crear proyectos, asignar tareas a miembros del equipo y ver el avance de cada proyecto.
```

**3. Aclaraciones:**
```
/speckit-clarify
```

**4. Plan** (aquí SÍ se habla de tecnología):
```
/speckit-plan Usar Python con Flask, base de datos SQLite y HTML/CSS simple para el frontend.
```

**5. Tareas, análisis e implementación:**
```
/speckit-tasks
/speckit-analyze
/speckit-implement
```

---

## Para una nueva funcionalidad

La constitución se hace **una sola vez**. Para cada funcionalidad nueva repite desde el paso 2:

```
/speckit-specify  →  /speckit-clarify  →  /speckit-plan  →  /speckit-tasks  →  /speckit-analyze  →  /speckit-implement
```

Cada funcionalidad queda en su propia carpeta numerada: `specs/001-...`, `specs/002-...`, etc.

---

## Estructura de carpetas

```
gestion_proyectos/
├── .claude/skills/        # Comandos /speckit-* para Claude Code
├── .specify/
│   ├── memory/
│   │   └── constitution.md   # Principios del proyecto
│   ├── scripts/powershell/   # Scripts auxiliares de Spec Kit
│   └── templates/            # Plantillas de spec, plan, tasks y checklist
└── specs/                 # (se crea al usar /speckit-specify)
    └── 001-mi-funcionalidad/
        ├── spec.md
        ├── plan.md
        └── tasks.md
```

---

## Preparación de datos (funcionalidad 001)

Prepara los datos de simulación NPPAD (carpeta `Operation_csv_data`) para entrenar y evaluar después un clasificador de accidentes PWR, sin fuga de información: las simulaciones se reparten completas (70/15/15, semilla 42), una simulación nunca está en dos conjuntos y el escalador se ajusta solo con entrenamiento.

**Instalación** (Python 3.11 o superior, desde la raíz del repositorio):

```
pip install -e ".[dev]"
```

**Ejecución** (un solo comando; imprime el reporte y escribe `data_processed/`):

```
preparar-datos
```

Equivale a `python -m preparacion_datos`. Opciones: `--origen RUTA` (por defecto `../IA-Nuclear/NuclearPowerPlantAccidentData/Operation_csv_data`, solo lectura), `--salida RUTA`, `--semilla N` y `--referencia RUTA` o `--sin-referencia`. Si un archivo de origen es defectuoso, el comando termina con código 1, nombra el archivo y la causa, y no escribe ningún conjunto.

**Salida** en `data_processed/` (se regenera con el comando; no se edita a mano):

| Archivo | Contenido |
|---|---|
| `X_train/val/test.npy` | `(N,150,12)` float32: 12 variables de planta escaladas |
| `y_train/val/test.npy` | `(N,)` int64: 0 = NORM, 1 = LOCA, 2 = LOCAC, 3 = ATWS |
| `margins_train/val/test.npy` | `(N,150,7)` float64: 7 márgenes térmicos sin escalar |
| `scaler_mean.npy`, `scaler_std.npy` | `(12,)` parámetros de escala, ajustados solo con entrenamiento |
| `metadata.json` | conteos, simulaciones de cada conjunto, advertencias y limitaciones |

Normal y ATWS tienen una sola simulación en el dataset: van completas a entrenamiento y no tienen muestras de validación ni de prueba; el reporte lo advierte.

**Pruebas**: `pytest`. Detalle y validaciones: [specs/001-preparacion-datos/quickstart.md](specs/001-preparacion-datos/quickstart.md).

---

## Preprocesamiento PWR 3L (funcionalidad 002, KAN-18)

Prepara las corridas de la planta **PWR 3L** (2705 MWt, un dato por segundo; carpeta `PWR 3L`) en muestras de **300 pasos de 1 s** con **cinco clases**: NORM (0), LOCA (1), LOCAC (2), ATWS (3) y TRIP_OK (4). Es una planta distinta de NPPAD: paquete, comando y salida propios, sin mezclar datos. Las corridas se reparten por **grupos completos** (gemelas ATWS/TRIP_OK juntas; LOCA y LOCAC de igual área de rotura juntas), ≈ 70/15/15 con semilla 42 (reparto y verificación de fuga de 004), el escalador se ajusta solo con entrenamiento (003) y el paso de muestreo se mide desde `TIME` (003).

**Ejecución** (tras `pip install -e ".[dev]"`; imprime el reporte y escribe `data_processed_pwr3l/`):

```
preparar-pwr3l
```

Equivale a `python -m preparacion_pwr3l`. Opciones: `--origen RUTA` (por defecto `../IA-Nuclear/PWR 3L`, solo lectura), `--salida RUTA` y `--semilla N`. Un archivo defectuoso termina con código 1, nombra el archivo y la causa, y no escribe nada.

**Salida** en `data_processed_pwr3l/` (se regenera; no se edita a mano):

| Archivo | Contenido |
|---|---|
| `X_train/val/test.npy` | `(N,300,26)` float32: 26 variables medibles escaladas (sin `WLR`) |
| `y_train/val/test.npy` | `(N,)` int64: 0 = NORM, 1 = LOCA, 2 = LOCAC, 3 = ATWS, 4 = TRIP_OK |
| `margins_train/val/test.npy` | `(N,300,7)` float64: 7 márgenes térmicos sin escalar |
| `scaler_mean.npy`, `scaler_std.npy` | `(26,)`, ajustados solo con entrenamiento |
| `metadata.json` | corridas y grupos de cada conjunto (orden de las filas), corridas excluidas con su motivo, advertencias y limitaciones |

Con la carpeta real: 109 corridas encontradas → 91 muestras (63 / 15 / 13). No aportan muestra las 6 OOD, las 3 descartadas por el equipo (R07, R27, R28) y 9 corridas con menos de 300 filas (se excluyen con aviso; no se rellenan).

**Pruebas**: `pytest tests/pwr3l`. Detalle: [specs/002-preprocesamiento-pwr3l/quickstart.md](specs/002-preprocesamiento-pwr3l/quickstart.md).

---

## División sin fuga de datos (funcionalidad 004)

Reparte las corridas usables de **PWR 3L** en entrenamiento, validación y prueba por corrida completa, sin fuga de datos:

- Las LOCA y LOCAC con **la misma área de rotura** van al mismo conjunto (división pareada por severidad).
- Cada ATWS va con su **gemela TRIP_OK**.
- Los grupos se reparten por familia (NORM; LOCA y LOCAC; ATWS y TRIP_OK) hacia 70/15/15, de mayor a menor tamaño, con semilla 42.
- Una verificación independiente comprueba que ninguna corrida ni grupo quede en dos conjuntos.

```python
from preparacion_pwr3l.lectura import cargar_corridas
from preparacion_pwr3l.grupos import formar_grupos
from preparacion_pwr3l.particion import repartir
from preparacion_pwr3l.verificacion import verificar_reparto

corridas = cargar_corridas("../IA-Nuclear/PWR 3L")
reparto = repartir(formar_grupos(corridas))   # verifica su propio resultado
verificar_reparto(corridas, reparto)          # con todas las corridas, también las excluidas
print(reparto.conteos)
```

`preparar-datos` (NPPAD) también verifica su partición: si encontrara una fuga, termina con código 1 y el mensaje `FUGA DE DATOS` sin publicar nada.

**Pruebas con los datos reales**: si IA-Nuclear no está en `../IA-Nuclear`, indica su ruta con la variable `IANUCLEAR_DATOS` (PowerShell: `$env:IANUCLEAR_DATOS = "C:\ruta\IA-Nuclear"`). Detalle: [specs/004-division-sin-fuga/quickstart.md](specs/004-division-sin-fuga/quickstart.md).

---

## Clasificador de Etapa 1 (funcionalidad 005)

Una Bi-LSTM que, cada segundo, mira los últimos 30 s de las 26 variables medibles de **PWR 3L** y recomienda la familia del evento: **NORM** (operación normal), **LOCA** (rama caliente o fría) o **TRANS** (transitorio con disparo: ATWS o TRIP_OK). Se entrena con el reparto sin fuga de 004, el escalado de 003, pesos de clase para el desbalance y parada por validación. Es **consultivo**: recomienda, no actúa sobre la planta.

**Instalación** (PyTorch para CPU):

```powershell
uv pip install --python .venv\Scripts\python.exe -e ".[dev]"
uv pip install --python .venv\Scripts\python.exe torch --index-url https://download.pytorch.org/whl/cpu
```

**Entrenar y evaluar**:

```powershell
.venv\Scripts\entrenar-etapa1.exe --origen "D:\Personal\IANuclear\PWR 3L" --salida modelos\etapa1
```

Deja en `modelos\etapa1\` (no se versiona) `modelo.pt`, `modelo.json`, `reporte.json` y `reporte.txt`, e imprime el reporte: métricas por familia, exhaustividad a 1–30 s del inicio del evento, tiempo de confirmación de cada corrida de prueba (≥ 0,80 dos segundos seguidos), falsas alarmas y metas.

**Usar el modelo**:

```python
from clasificador_etapa1.prediccion import cargar
resultado = cargar("modelos/etapa1").clasificar(serie)   # serie: (T, 26) sin escalar, hasta el instante actual
# {"probabilidades": {...}, "recomendacion": "LOCA" | ... | "INCIERTO", "aviso": "Recomendación consultiva: ..."}
```

Resultados y detalle: [specs/005-clasificador-etapa1/quickstart.md](specs/005-clasificador-etapa1/quickstart.md).

---

## Regla determinista de ATWS (funcionalidad 006, KAN-22)

Regla fija y explicable para el canal rápido de **PWR 3L**. Si hay **demanda de disparo** del reactor y el flujo neutrónico (PWNT) sigue por encima de un umbral **2 s después**, recomienda **«posible ATWS»**. Es **consultiva**: no actúa sobre la planta ni sustituye la protección.

- **Demanda de disparo** = primera señal del sistema de protección en el registro de eventos (`*.dat`: Low SG Level, Turbine trip, RCP-A trip, Scram …) o PWNT ≥ 118 % (alto flujo), más el retardo de la lógica de protección para ese tipo de señal.
- **Calibración solo con entrenamiento** del reparto de 004: los retardos por tipo (el mayor tiempo señal → «Reactor Scram») y el umbral (punto medio entre el ATWS con menor flujo y el no-ATWS con mayor flujo).

```
evaluar-regla-atws                    # o: python -m regla_atws
```

Opciones: `--origen` (por defecto `../IA-Nuclear/PWR 3L`), `--salida` (`resultados_regla_atws`) y `--semilla` (42). Escribe `regla.json`, `evaluacion.csv` (una fila por corrida) y `resumen.json`.

**Resultado con la carpeta real**:
- Umbral: 19.3 % del PWNT inicial. Margen en entrenamiento: el ATWS con menor flujo queda en 32.9 % y el no-ATWS con mayor flujo en 5.7 %.
- **18 de 18 ATWS detectados**, todos en ≤ 3 s desde la demanda.
- **1 falsa alarma** (R54, en validación). Es un disparo correcto por turbina, un tipo de señal sin ejemplo en entrenamiento: recibe el mayor retardo de entrenamiento (2.5 s), y el real es de 5 s.

Detalle: [specs/006-regla-atws/quickstart.md](specs/006-regla-atws/quickstart.md).

---

## Tiempo de detección desde la falla (funcionalidad 008, KAN-25)

Mide cuánto tardan el clasificador de Etapa 1 (005) y la regla de ATWS (006) en reconocer el evento en **PWR 3L**. Reproduce cada corrida de validación y de prueba segundo a segundo, de forma causal: en cada segundo solo usa los datos hasta ese segundo. El tiempo se cuenta **desde el instante de la falla**, no desde el inicio de la ventana ni desde el inicio que detectó el validador. No entrena ni ajusta nada.

- **Instante de la falla.** En ATWS y TRIP_OK es la primera línea del Transient Report (`*.dat`, con t > 0) que registra la acción iniciadora: cierre de una FWIV, «RCP-A trip», «Turbine Trip Control Change: True» o la válvula de la turbina del AFW al 100 %. En las demás corridas el registro no anota la rotura, así que se usa el **instante programado**: el retardo de la falla en `config.json` (sin contar la falla 8) o el `_t<n>` del nombre de la carpeta.
- **Corrida incierta.** Es aquella en la que el validador ve cambios más de 2 s antes del instante de la falla. Se informa aparte y no cuenta para la meta de diagnóstico.
- **Diagnóstico.** Es el primer segundo τ en que la familia correcta tiene probabilidad ≥ 0,80 dos segundos seguidos, con τ − 1 ≥ t_falla. El tiempo es τ − t_falla.
- **ATWS.** Es la decisión «posible ATWS» de la regla menos la demanda de disparo. El tiempo desde la falla se da como dato.

```powershell
.venv\Scripts\medir-tiempo-deteccion.exe --origen "D:\Personal\IANuclear\PWR 3L" --modelo modelos\etapa1   # o: python -m tiempo_deteccion
```

Opciones: `--origen`, `--modelo` (`modelos/etapa1`, publicado por `entrenar-etapa1`), `--salida` (`resultados_tiempo_deteccion`) y `--semilla` (42; debe ser la del modelo, o el comando termina con código 1).

El comando escribe cuatro archivos:
- `tiempos.json`: por corrida, resumen, metas, falsas alarmas, confusiones, inciertas e instantes.
- `tiempos.csv`: una fila por corrida.
- `lineas_tiempo.csv`: una fila por corrida y segundo, con las probabilidades, la familia confirmada y la decisión de ATWS.
- `reporte.txt`: el reporte legible.

**Cómo leer las metas**:
- `diagnostico_10s` cuenta las corridas de evento de prueba no inciertas confirmadas en ≤ 10 s desde la falla.
- `atws_3s` cuenta los ATWS de validación y prueba reconocidos en ≤ 3 s desde la demanda. La regla no usó validación para calibrarse.

**Resultado con la carpeta real** (≈ 1 min, idéntico en dos ejecuciones):
- Instante de la falla: 72 corridas de evento (29 del registro y 43 programado). Hay 5 inciertas: R22, R47, R48, R54 y R99; ninguna está en prueba.
- **Diagnóstico ≤ 10 s: NO CUMPLE (5 de 10 en prueba).** TRANS: 5 de 5, en 2–5 s. LOCA: 0 de 5, en 19 s (100 cm²), 120–121 s (10 cm²) y no detectada (5 cm²).
- **ATWS ≤ 3 s desde la demanda: CUMPLE (6 de 6;** solo prueba, 3 de 3), en 2–2,5 s.
- Falsas alarmas en prueba: 0 de la Etapa 1 y 0 de la regla. En validación, 1 de la regla (R54, la misma de 006).

Detalle: [specs/008-tiempo-desde-falla/quickstart.md](specs/008-tiempo-desde-falla/quickstart.md).

---

## Clasificador de Etapa 2 (funcionalidad 009)

Una Bi-LSTM que separa la rotura en **rama caliente (LOCA)** de la rotura en **rama fría (LOCAC)** cuando la Etapa 1 detecta la familia LOCA en **PWR 3L**. Utiliza como entrada los dos canales de desviación pico causal de potencia térmica (`PWR`) y flujo neutrónico (`PWNT`) previa al scram. Si la confianza es menor al 80 %, el sistema se abstiene (`UNCERTAIN`). Si la Etapa 1 no indica LOCA, devuelve `NO_APLICA`. La salida es **consultiva**: recomienda, no actúa sobre la planta.

**Entrenar y evaluar**:

```powershell
.venv\Scripts\entrenar-etapa2.exe --origen "C:\Users\Administrador\Desktop\Nuecleare\IA-Nuclear\PWR 3L" --salida modelos\etapa2
```

Deja en `modelos\etapa2\` (no se versiona) `modelo.pt`, `modelo.json`, `reporte.json` y `reporte.txt`, e imprime el reporte con las métricas con abstención, horizontes a 1–30 s, resultado por corrida y por rango de área.

**Usar el modelo en cascada**:

```python
from clasificador_etapa2.prediccion import cargar
etapa2 = cargar("modelos/etapa2")
resultado = etapa2.clasificar(serie, familia_etapa1="LOCA")  # serie: (T, 2) de [PWR, PWNT] crudas
```

Detalle: [specs/009-clasificador-etapa2/quickstart.md](specs/009-clasificador-etapa2/quickstart.md).

---

## Documentación del Dataset — Fase 1 (funcionalidad 010)

Documentación técnica integral del dataset de simulación de accidentes en reactores PWR (dataset **NPPAD** de la Universidad Tsinghua generado con **PCTRAN**):
- **Origen y licenciamiento**: Simulador termohidráulico PCTRAN (Micro-Simulation Technology), proyecto NPPAD (THU-INET, Sci Data 2022, licencia MIT), modelo PWR comercial de 2 lazos al 100 % de potencia nominal.
- **Variables**: Catálogo detallado de las 12 variables de entrada normalizadas para el Bi-LSTM (lazo primario y neutrónica) y las 7 variables de margen térmico en unidades físicas reales.
- **Partición sin fuga**: Reparto 70 % train, 15 % val y 15 % test por simulación completa (*group split*).
- **Limitaciones conocidas**: Declaración transparente de la ausencia de test en NORM por longitud insuficiente (302 < 450 filas), autocorrelación temporal en NORM y ATWS por archivo único, y fuerte desbalance de clases.
- **Metadatos canónicos**: Estructura JSON disponible en [data_processed/metadata.json](data_processed/metadata.json).

Documento técnico completo: [docs/README_FASE1.md](docs/README_FASE1.md).

---

## Evaluación del Diagnóstico — Métricas, Abstenciones y Validación Cruzada (funcionalidad 011)

Subsistema de evaluación rigurosa del diagnóstico para reactores PWR (PWR 3L) que transparenta la incertidumbre y previene la sobrestimación del desempeño:
- **Métricas conjuntas**: Reporta juntas la **exactitud con abstención** (contando `UNCERTAIN` como no acierto), la **tasa de abstención** (cuando la confianza softmax es menor al 80 %) y la **tasa de errores con confianza alta** ($\ge 0.80$). Garantiza la identidad muestral: $\text{Acc}_{\text{abst}} + \text{Tasa}_{\text{abst}} + \text{Tasa}_{\text{err}} = 1.0$.
- **Matriz de confusión rectangular $3 \times 4$**: Desglosa las clases verdaderas (`NORM`, `LOCA`, `TRANS`) frente a las predicciones (`NORM`, `LOCA`, `TRANS`) y la columna consultiva de abstención (`UNCERTAIN`).
- **Intervalos de confianza al 95 %**: Calcula intervalos exactos de Wilson para todas las proporciones binomiales en validación y prueba, evitando colapsos a cero en muestras pequeñas.
- **Validación cruzada agrupada (*Group K-Fold*, $k=5$)**: Particiona las corridas en 5 folds disjuntos agrupando pares de severidad (LOCA/LOCAC) y gemelos ATWS sin ninguna fuga de información (*Principio II*). Reporta media, desviación estándar e intervalos con distribución $t$-Student.
- **Línea de órdenes `evaluar-diagnostico`**: Genera atómicamente `evaluacion_diagnostico.json` y `evaluacion_diagnostico.txt`.

**Ejecución de la evaluación**:

```powershell
.venv\Scripts\evaluar-diagnostico.exe --origen "C:\Users\Administrador\Desktop\Nuecleare\IA-Nuclear\PWR 3L" --salida resultados_evaluacion_diagnostico
```

Detalle: [specs/011-evaluacion-diagnostico/quickstart.md](specs/011-evaluacion-diagnostico/quickstart.md).

---

## Estimador Térmico FNN-SELU con Penalización Física (funcionalidad 012)

Entrena un estimador consultivo **FNN-SELU** de 7 capas (inicialización LeCun normal) para predecir simultáneamente **DNBR(t)** y **PCT(t)** (`TPCT`) segundo a segundo sobre **PWR 3L** a partir de 130 características estrictamente causales (26 variables relativas a `t=0` y 4 estadísticos acumulados hasta `t`):
- **Representación sin valores negativos (`--modo-dnbr`)**:
  - `log` (por defecto): predice `log(DNBR)` normalizado e invierte mediante `exp()`, equilibrando el peso del error en la región de plena potencia (`DNBR ≈ 2.29`) frente a valores post-scram (`> 10000`) y garantizando `DNBR > 0`.
  - `acotado`: acota `DNBR` al rango de interés `[1.0, 5.0]` con recorte físico positivo.
- **Penalización física (PINN loss)**: penaliza predicciones desnormalizadas por debajo de los pisos físicos `DNBR < 1.0` y `PCT < 100.0 °C` durante el entrenamiento; selecciona el mejor checkpoint por `val_mse` puro.
- **Tiempos y hardware**: registra `duracion_s` por época, resumen estadístico de tiempos y ficha completa de hardware en `modelo.json` y `reporte.json`.

**Entrenar y evaluar**:

```powershell
.venv\Scripts\entrenar-estimador-termico.exe --origen "C:\Users\Administrador\Desktop\Nuecleare\IA-Nuclear\PWR 3L" --salida modelos\estimador_termico --modo-dnbr log
```

Detalle: [specs/012-fnn-selu-fisica/quickstart.md](specs/012-fnn-selu-fisica/quickstart.md).

---

## Búsqueda del tamaño de la red FNN-SELU (funcionalidad 012)

Elige el tamaño de la red FNN-SELU que estima en cada segundo el margen térmico (**DNBR** y **PCT**) de **PWR 3L** a partir de las 26 variables medibles. Compara 12 tamaños (anchos 32, 64, 128 y 256 × 3, 5 y 6 capas ocultas) con la red de 10 neuronas de Qi Lu et al. (10 × 6) como referencia.

- **Entradas causales.** En cada segundo t se usa x(t) − x(0) y la media, el máximo, el mínimo y la desviación acumulados en [0, t]: 130 entradas. Las variables de margen nunca son entradas. El DNBR se acota a [1, 5].
- **Validación cruzada sin fuga.** Usa 5 particiones de las 78 corridas de entrenamiento y validación de 004. Cada grupo de 004 queda entero en una partición, y cada familia se reparte entre todas. El escalado se ajusta solo con el entrenamiento de cada partición. Todas las configuraciones usan las mismas particiones y el mismo entrenamiento: 20 épocas, Adam con tasa 3·10⁻⁴ y lotes de 256.
- **Región de plena potencia.** Son los segundos con PWNT ≥ 98 % del valor inicial de la corrida, donde el DNBR está cerca de su límite.
- **Elección.** El criterio es el error combinado en plena potencia: (MAE_DNBR/σ + MAE_PCT/σ)/2, con σ la dispersión de cada objetivo en esa región. Se aplica la regla de un error estándar: entre las configuraciones que no superan al mejor más su error estándar, gana la de menor error global y, si empatan, la de menos parámetros. El reporte informa también qué configuración se elegiría por el error global y compara cada una con la referencia mediante diferencias pareadas por partición.
- **Prueba.** La elegida y la referencia se reentrenan con las 78 corridas y se evalúan **una sola vez** en las 13 de prueba.

```powershell
.venv\Scripts\buscar-tamano-fnn.exe --origen "D:\Personal\IANuclear\PWR 3L"   # o: python -m busqueda_fnn
```

Opciones:

| Opción | Valor por defecto |
|---|---|
| `--origen` | Carpeta PWR 3L |
| `--salida` | `resultados_busqueda_fnn` |
| `--semilla` | 42 |
| `--epocas` | 20 |
| `--particiones` | 5 |

Publica juntos estos archivos, todos con el aviso consultivo:

| Archivo | Contenido |
|---|---|
| `busqueda.json` | Todo, con la definición de cada métrica |
| `particiones.csv` | Una fila por configuración y partición |
| `resumen.csv` | Una fila por configuración |
| `prueba.csv` | La elegida y la referencia |
| `reporte.txt` | El reporte en texto |

**Resultado con la carpeta real** (12 min en CPU; tablas idénticas en dos ejecuciones):

- **Elegida: 256 × 5** (297 218 parámetros). Tiene un error combinado en plena potencia de 0,67 ± 0,20 (EE); ninguna otra queda dentro de su error estándar.
- Por error global se elegiría 128 × 5. Las dos no coinciden.
- Frente a la referencia 10 × 6 (1,39 ± 0,83), la elegida mejora el error en plena potencia en 0,72 (EE 0,64), apenas más de un error estándar. Ninguna otra configuración supera a la referencia por más de un error estándar en esa región.
- En plena potencia, la PCT apenas varía (σ ≈ 2 °C), así que su error domina el criterio. La partición 1 (σ_PCT = 0,9 °C) infla los errores de todas.
- El tamaño no ordena el error de forma monótona: las diferencias entre configuraciones son del orden de su dispersión entre particiones.
- **Prueba (13 corridas):**

| Configuración | MAE DNBR (plena) | MAE PCT (plena) | R² global (DNBR / PCT) |
|---|---|---|---|
| 256 × 5 | 0,048 | 1,3 °C | 0,987 / 0,997 |
| 10 × 6 | 0,032 | 2,9 °C | 0,961 / 0,992 |

Detalle: [specs/012-busqueda-tamano-fnn/quickstart.md](specs/012-busqueda-tamano-fnn/quickstart.md).

## Informe del Hito 1 (funcionalidad 007, KAN-27)

Consolida en un solo informe, listo para la presentación, los resultados de la Fase 2:
- **Etapa 1** (005, KAN-23): matriz y F1 por familia.
- **Regla de ATWS** (006, KAN-22).
- **Tiempo desde la falla** (008, KAN-25): metas de 10 s y 3 s.
- **Etapa 2** (009, KAN-24).
- **Evaluación con abstención y validación cruzada** (011, KAN-26).

**No reentrena ni recalcula nada**: lee los archivos que publica cada comando y guarda el SHA-256 de cada uno. Es **consultivo**.

```
entrenar-etapa1 && evaluar-regla-atws && medir-tiempo-deteccion && entrenar-etapa2 && evaluar-diagnostico --modelo modelos/etapa1
informe-hito1                     # → informe_hito1/hito1.md y hito1.json
```

Si falta un archivo, termina con código 1 y nombra el comando que lo genera. Copia del informe con los resultados reales del 2026-11-04: [specs/007-hito1-resultados/hito1-2026-11-04.md](specs/007-hito1-resultados/hito1-2026-11-04.md).

---

## Explicabilidad local con SHAP (funcionalidad 015)

Indica **qué sensores justifican cada diagnóstico** de las Etapas 1 y 2 de **PWR 3L**, con una frase legible en unidades físicas (por ejemplo: «Presión del primario (P) bajó 12,3 bar en los últimos 30 s (de 158,2 a 145,9 bar); por debajo de lo normal; empuja hacia LOCA (+0,213)»). La atribución local se calcula con **SHAP** y hay un **método de respaldo por oclusión**, que se usa cuando SHAP no está disponible, falla o no cumple la aditividad, y que sirve para contrastar ambos métodos. La explicación es **consultiva**: describe la decisión del modelo, no la causa física del evento, y no sustituye al diagnóstico ni a la regla de ATWS.

**Preparar** (SHAP es opcional; sin él se explica solo por oclusión):

```powershell
uv pip install -e ".[explicabilidad]"
```

**Ejecutar** (necesita `modelos\etapa1` y `modelos\etapa2` ya entrenados):

```powershell
.venv\Scripts\explicar-diagnostico.exe --origen "C:\Users\Administrador\Desktop\Nuecleare\IA-Nuclear\PWR 3L"
```

Opciones: `--etapa1`, `--etapa2`, `--salida` (por defecto `resultados_explicabilidad`), `--semilla` (42) y `--sin-shap` para forzar la oclusión. Códigos de salida: 0 correcto, 1 error de datos, de modelos o de fuga, 3 falta PyTorch.

Publica de forma atómica, en `resultados_explicabilidad\` (no se versiona): `explicaciones.csv`, `resumen_sensores.csv`, `fidelidad.csv`, `acuerdo.csv`, `explicabilidad.json`, `reporte.txt` y `tiempos.csv`. Con la misma semilla todo es idéntico salvo `tiempos.csv`.

**Cómo funciona.** Cada sensor es un «jugador»: 26 en la Etapa 1 y los canales `PWR` y `PWNT` en la Etapa 2. Un sensor ausente se reemplaza por su valor de operación normal (mediana de las corridas NORM de entrenamiento). Se listan hasta 3 sensores con aporte positivo de al menos 0,01. Si el diagnóstico es `INCIERTO` o `UNCERTAIN`, se explican las dos clases más probables y se dice que no es firme.

**Limitaciones.** Los sensores redundantes de los lazos A y B se reparten el aporte; hay solo 13 corridas de prueba; la explicación no es causal; y con los datos reales la Etapa 2 casi no discrimina (aportes de 0,001 a 0,005), de modo que sus explicaciones son débiles.

Uso desde Python:

```python
from clasificador_etapa1.prediccion import cargar
from explicabilidad.explicador import explicar_etapa1
resultado = explicar_etapa1(cargar("modelos/etapa1"), serie, referencia)  # serie: (T, 26) crudas
```

Detalle y resultados: [specs/015-explicabilidad-shap/quickstart.md](specs/015-explicabilidad-shap/quickstart.md).

---

## Evaluación integrada de la Fase 4 (funcionalidad 016-evaluacion-integrada-fase4)

Ejecuta el asistente consultivo de **PWR 3L** sobre **todo el conjunto de prueba**, segundo a segundo, y guarda las recomendaciones y las explicaciones de cada corrida. En cada segundo reúne, sin modificar los paquetes existentes: el diagnóstico de la **Etapa 1** (familia con p ≥ 0,80 o `INCIERTO`), la rama de la **Etapa 2** cuando la Etapa 1 dice LOCA, la decisión de la **regla de ATWS** (causal: `sin demanda`, `en espera`, `posible ATWS` o `sin ATWS`), el **procedimiento de emergencia** de 014, las **alertas térmicas** posteriores al disparo (contrastadas con las curvas reales del simulador) y, en los instantes fijos de 015, la **explicación** de qué sensores justifican el diagnóstico. La salida es **consultiva**: el operador valida y decide, y nada sustituye a la regla de ATWS ni a la lógica de protección.

**Preparar y ejecutar** (necesita `modelos\etapa1`, `modelos\etapa2` y `modelos\estimador_termico` ya entrenados; si falta alguno el comando termina con código 1 y dice cómo obtenerlo):

```powershell
.venv\Scripts\evaluar-fase4.exe --origen "C:\Users\Administrador\Desktop\Nuecleare\IA-Nuclear\PWR 3L"
```

Opciones: `--modelos` (por defecto `modelos`), `--salida` (por defecto `resultados_evaluacion_fase4`), `--semilla` (42) y `--sin-shap` para explicar solo por oclusión. Códigos de salida: 0 correcto, 1 error de datos, de modelos o de fuga de datos, 3 falta PyTorch.

Publica de forma atómica, en `resultados_evaluacion_fase4\` (no se versiona), ocho archivos: `linea_tiempo.csv` (una fila por corrida y segundo), `explicaciones.csv` y `explicaciones.json`, `resumen_familias.csv`, `alertas.csv`, `resumen.json`, `reporte.txt` y `tiempos.csv`. Con la misma semilla todo es idéntico salvo `tiempos.csv`, que depende de la máquina. Si un modelo se entrenó con una corrida de prueba, el comando se detiene con «FUGA DE DATOS» y no publica nada.

**Resultados con los datos reales (13 corridas de prueba, 2026-12-14, ≈ 35 s):**

| Meta | Resultado |
|---|---|
| Diagnóstico correcto en ≤ 10 s desde la falla (008) | **5 de 10 (50 %): no cumple** |
| ATWS reconocido por la regla en ≤ 3 s desde la demanda (008) | 3 de 3: cumple |
| Sin errores de confianza alta (005 y 009) | 13 de 13 corridas: cumple |

Ningún segundo tuvo una familia equivocada con p ≥ 0,80, pero con mucha abstención: 439 de 885 segundos de las corridas NORM y 535 de 1 300 segundos LOCA posteriores a la falla quedaron como `INCIERTO`. La regla de ATWS reconoció 3 de 3 ATWS sin falsas alarmas.

**Limitaciones (también las desfavorables):**

- Hay solo **13 corridas de prueba**: las proporciones son orientativas, no estadísticas.
- La **Etapa 2** nunca decide con confianza (765 segundos `UNCERTAIN`, 0 con rama correcta) y solo se ejecuta cuando la Etapa 1 diagnostica LOCA (535 segundos no se ejecutó); coincide con el reporte de 009.
- **Ninguna corrida de prueba alcanza los límites térmicos** (DNBR < 1,3 y PCT > 1204 °C, propuestos y sin validar con la experta), ni con la estimación ni con las curvas reales: el contraste de alertas no tiene casos positivos y **no demuestra que las alertas funcionen**.
- En 73 segundos de una corrida (R96) la regla dice «posible ATWS» y la Etapa 1 no diagnostica TRANS; se registra el **conflicto** sin resolverlo.
- El procedimiento esperado por clase y la tabla de procedimientos son propuestas sin validar; en ATWS se espera FR-S.1 desde la falla, aunque la regla solo decide tras la demanda de disparo más su espera (38 segundos «distinto»).
- La explicación **no es causal** y los sensores redundantes de los lazos A y B se reparten el aporte.

Detalle, definiciones de cada meta y la comprobación manual: [specs/016-evaluacion-integrada-fase4/quickstart.md](specs/016-evaluacion-integrada-fase4/quickstart.md) y [ENTREGABLES-016-evaluacion-integrada-fase4.md](ENTREGABLES-016-evaluacion-integrada-fase4.md).
---

## Explicaciones Contrafácticas (funcionalidad 016)

Responde **qué variables físicas tendrían que cambiar** (y en qué magnitud, usando unidades reales del catálogo de sensores PWR 3L) para que el recomendador EOP de la Etapa 1 cambie el procedimiento recomendado (`E-1, ES-1.2`, `E-0`, `FR-S.1`, `NORM` o `INCIERTO`).

- **Combinaciones de más de dos variables (`k = 1..max_variables`)**: además de probar variables individuales (`k=1`) y pares (`k=2`), busca progresivamente combinaciones de `k = 3, 4, 5, ...` (`--max-variables 5` por defecto, hasta `26`) ordenadas por sensibilidad hacia cada familia objetivo, priorizando cambios firmes de procedimiento y usando abstención (`INCIERTO`) como respaldo honesto.
- **Cero fuga y causalidad estricta**: los perfiles objetivo `(30, 26)` por familia se calculan exclusivamente sobre las corridas de entrenamiento listadas en `modelo.json` (`verificar_modelo`), y las explicaciones en `t` usan solo datos `<= t`.
- **Resultados con el dataset real PWR 3L**: sobre 23 instantes de prueba (`+10 s` y `+30 s` en eventos; `t = 60 s` en `NORM`), explorar combinaciones `k > 2` eleva la cobertura de **78,3 % (`k <= 2`) a 100,0 % (`k <= 5`)** (+21,7 %, 6 casos resueltos con `k = 3..5`) con mediana de **10,3 ms** por explicación.

**Ejecutar**:

```powershell
.venv\Scripts\explicar-contrafacticos.exe --origen "C:\Users\Administrador\Desktop\Nuecleare\IA-Nuclear\PWR 3L" --etapa1 modelos\etapa1 --salida resultados_contrafacticos --max-variables 5
```

Detalle: [specs/016-explicaciones-contrafacticas/quickstart.md](specs/016-explicaciones-contrafacticas/quickstart.md).

---

## Consola del Operador Bilingüe ES/EN (funcionalidad 017)

Página HTML5 autosuficiente (`consola_operador.html` + `datos_consola.json`, sin dependencias externas ni servidor web) para reproducción paso a paso del transitorio (`t = 0..299 s`) con selector de idioma `ES / EN` (terminología nuclear técnica en inglés: *reactor trip*, *scram*, *setpoint*).

- **Diagnóstico y procedimiento EOP**: combina Etapa 1 (`NORM`, `LOCA`, `TRANS`, `INCIERTO`), Etapa 2 opcional (`LOCA`, `LOCAC`, `UNCERTAIN`), regla ATWS (`scram` omitido tras disparo) y mapeo a procedimientos Westinghouse (`E-1, ES-1.2`, `E-0`, `FR-S.1`, `NORM`, `INCIERTO`).
- **Márgenes térmicos y alertas**: curvas `DNBR(t)` y `PCT(t)` del estimador FNN-SELU frente al simulador, límites `1.3` / `1204 °C` y alertas post-disparo filtradas estrictamente a `t >= t_disparo`.
- **Explicación dual sincronizada**: sensores más influyentes (`explicabilidad`) junto con la explicación contrafáctica (`contrafacticos`, variables físicas y magnitudes necesarias para cambiar el procedimiento).

**Ejecutar**:

```powershell
.venv\Scripts\construir-consola.exe --origen "C:\Users\Administrador\Desktop\Nuecleare\IA-Nuclear\PWR 3L" --etapa1 modelos\etapa1 --etapa2 modelos\etapa2 --estimador modelos\estimador_termico --salida resultados_consola
```

Detalle: [specs/017-consola-operador-bilingue/quickstart.md](specs/017-consola-operador-bilingue/quickstart.md).

---

## Consejos

- **No te saltes pasos obligatorios**: cada comando usa lo que generó el anterior.
- **Revisa y edita** los archivos generados (`spec.md`, `plan.md`, `tasks.md`) antes de pasar al siguiente paso. Puedes modificarlos a mano.
- En `/speckit-specify` **no menciones tecnologías**; eso va en `/speckit-plan`.
- Si los comandos `/speckit-*` no aparecen, cierra y vuelve a abrir Claude Code en esta carpeta.
- Para actualizar la herramienta `specify`:
  ```
  python -m uv tool install specify-cli --force --from git+https://github.com/github/spec-kit.git
  ```
