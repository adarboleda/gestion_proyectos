# Research: Explicabilidad local con SHAP y respaldo por oclusión

## 1. Qué se explica y con qué jugadores

- **Decisión**: cada sensor (26 en Etapa 1) o canal (PWR y PWNT en Etapa 2) es un jugador; su ventana completa de 30 s se trata como una unidad. El valor de una coalición `S` es la probabilidad de la clase explicada cuando los jugadores fuera de `S` se reemplazan, en toda la ventana, por su referencia.
- **Razón**: la tarea pide «qué sensores» justifican el diagnóstico, no qué segundo. Con jugadores por sensor, el aporte agrupa los 30 pasos en un valor firmado (la decisión aclarada del 14-12-2026) y la aditividad es exacta: Σ aportes = P(clase | ventana real) − P(clase | todo en referencia). Es la misma noción de «quitar un sensor» que usa la oclusión, de modo que ambos métodos son comparables.
- **Alternativas**: DeepExplainer y GradientExplainer sobre las 780 entradas (26 × 30), que obligarían a sumar por sensor y dan aditividad aproximada con una LSTM; descartadas por el cálculo más lento, la aditividad no exacta y porque el operador no lee 780 aportes.

## 2. SHAP

- **Decisión**: `shap.KernelExplainer` con un único dato de fondo (todo en referencia, vector de ceros) y la instancia en unos; la función del modelo construye la ventana mezclando datos reales y de referencia. Con 26 jugadores se usan 2048 coaliciones muestreadas; con 2 jugadores se enumera todo (exacto). Se fija `np.random.seed(semilla)` antes de cada llamada.
- **Razón**: prototipo medido en este equipo: Bi-LSTM de 32 unidades, 26 jugadores, 0,19 s por explicación, suma de aportes igual a la salida del modelo y resultados idénticos en dos ejecuciones con la misma semilla. KernelExplainer es independiente de la arquitectura (sirve igual para 009).
- **Alternativa**: implementar los valores de Shapley a mano; descartada porque la tarea pide SHAP. Se mantiene como objetivo de prueba el comparar con la enumeración exacta en 2 jugadores.
- **Dependencia**: `shap` 0.54.1 instalado en `.venv` sin conflictos con numpy 2.5.4. Se declara como extra opcional `explicabilidad` (`shap>=0.45`).

## 3. Respaldo por oclusión

- **Decisión**: aporte del sensor `j` = P(clase | ventana real) − P(clase | ventana con `j` en referencia); un sensor a la vez. Se usa cuando SHAP no está instalado (`ImportError`) o falla (cualquier excepción), y siempre en la comparación.
- **Razón**: coste de `M + 1` evaluaciones, sin dependencias; por construcción coincide con SHAP en un juego aditivo y difiere cuando hay interacciones o sensores redundantes, que es justo lo que el contraste debe mostrar.
- **Limitación declarada**: con sensores redundantes (lazos A y B) la oclusión de uno solo subestima su aporte; el reporte lo señala.

## 4. Valor de referencia

- **Decisión (aclarada)**: mediana de cada sensor en las filas de las corridas NORM de entrenamiento, escalada con el escalador guardado, repetida los 30 pasos. Para Etapa 2, mediana de la desviación pico de PWR y PWNT en esas mismas corridas NORM de entrenamiento.
- **Razón**: «ocluir» equivale a «el sensor se comporta como en normalidad». Las corridas NORM de entrenamiento son las listadas en `modelo.json`; la Etapa 2 no entrena con NORM, pero esas corridas pertenecen al entrenamiento del reparto de 004, así que no hay fuga.
- **Alternativa descartada**: ceros del espacio escalado, porque la media de entrenamiento incluye corridas de evento.

## 5. Catálogo de sensores y unidades

- **Decisión**: un archivo de datos `catalogo.py` con las 26 variables y sus unidades, copiadas de la documentación experta del dataset (`D:/Personal/IANuclear/docs/respuesta_experta_fase5/Phase5_feedback_answers.md`, tabla de variables): presiones en bar, temperaturas en °C, caudales en t/h, niveles y potencia en %, nivel de la vasija en m, RM1 en unidades de PCTRAN. El ruido σ de cada sensor sale de la misma tabla (RM1: 5 % del valor).
- **PWR**: no figura en la tabla de 26 variables; se documenta como potencia térmica en % (fuente: `specs/009-clasificador-etapa2/research.md`, picos de PWR en %). Si falta una unidad, la frase la omite y lo declara.
- **Razón**: las unidades no se deducen del código; el repositorio no las traía. Son datos fijos con su fuente anotada, no una invención.

## 6. Frases en unidades físicas

- **Decisión**: por sensor, sobre la ventana real de `T = min(30, t + 1)` filas: valor inicial, valor final, cambio, y comparación con la referencia normal. Cambio relevante si `|Δ| ≥ 3σ` del catálogo; si no, «se mantuvo estable». Plantilla: «<nombre> (<variable>) <subió|bajó|se mantuvo> <Δ> <unidad> en los últimos <T> s (de <a> a <b> <unidad>); <valor respecto de lo normal>; empuja hacia <clase> (<aporte>).»
- **Razón**: separa el movimiento (lo que el operador ve en el tiempo) del nivel (si está fuera de lo normal) y no inventa tendencias bajo el ruido.
- **Etapa 2**: los canales son desviaciones pico sin ruido documentado, así que no rige la regla de 3σ: la frase cita el valor del pico en % (inicio y final de la ventana) y hacia qué rama empuja.
- **Qué sensores se listan**: en Etapa 1, hasta 3 con aporte positivo ≥ 0,01 (`APORTE_MIN`); en Etapa 2, siempre los 2 canales. `k` (3 y 1) solo se usa en la fidelidad y el acuerdo.
- **Sorteos al azar**: generador propio `default_rng(semilla + índice del diagnóstico)`, independiente del `np.random.seed` que usa SHAP, para que el orden de las llamadas no cambie los resultados.

## 7. Fidelidad frente al azar y acuerdo

- **Decisión**: para cada diagnóstico explicado, `fidelidad` = caída de la probabilidad de la clase al ocluir a la vez los `k` sensores señalados (k = 3 en Etapa 1, k = 1 en Etapa 2) frente a la caída media al ocluir `k` sensores sorteados (20 sorteos con semilla). Se publica la fracción de diagnósticos donde la explicación supera al azar y las medias, sin umbral previo.
- **Acuerdo**: coincidencia de los 3 primeros sensores de SHAP y oclusión (0 a 3; en Etapa 2, del primero) y correlación de Spearman entre sus aportes.
- **Razón**: sin etiquetas de «sensor correcto», estas dos medidas son la comprobación disponible; el reporte no promete que superen un umbral (Constitución III).

## 8. Instantes y datos de prueba

- **Decisión (aclarada)**: +10 s y +30 s desde el inicio del evento en cada corrida de prueba de evento; t = 60 s en las NORM. Las corridas de prueba salen de las listas del `modelo.json` de Etapa 1 (reparto de 004, semilla 42), verificando que no se crucen con entrenamiento. Etapa 2 se evalúa sobre las corridas LOCA y LOCAC de prueba como en 009 (Etapa 1 ideal).
- **Inicio del evento**: `clasificador_etapa1.eventos.inicios_evento`, igual que 005 y 009.

## 9. Casos especiales de diagnóstico

- **INCIERTO** (probabilidad máxima < 0,80): se explican las dos clases más probables, cada una con sus aportes, marcando que no hay diagnóstico firme.
- **Etapa 2 «no aplica»** (la Etapa 1 no dice LOCA): sin cálculo.
- **NORM**: la explicación dice qué sensores sostienen la normalidad; si ningún aporte supera el mínimo (0,01 en probabilidad), declara que ninguno se destaca.

## 10. Alcance excluido

La regla de ATWS (006), el estimador térmico (012) y el mapeo EOP (014) no se explican; la frase de la Etapa 1 para TRANS describe lo que ve el modelo sin reemplazar la decisión determinista de la regla.
