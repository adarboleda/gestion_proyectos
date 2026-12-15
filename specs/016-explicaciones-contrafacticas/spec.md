# Feature Specification: Explicaciones contrafácticas

**Feature Branch**: `016-explicaciones-contrafacticas`  
**Created**: 2026-12-14  
**Status**: Draft  
**Input**: User description: "Explicaciones contrafácticas. Responder qué variables tendrían que cambiar para que el sistema recomiende otro procedimiento. Probar también combinaciones de más de dos variables."

---

## Clarifications

### Session 2026-12-14

- Q1: ¿Cómo se define operativamente «que el sistema recomiende otro procedimiento»?  
  → A1: Se evalúa la recomendación con umbral `0.80` del clasificador de Etapa 1 (`clasificador_etapa1`) y se mapea al procedimiento EOP mediante `mapeo_eop.mapeo.procedimiento` (`NORM → []`, `LOCA → ["E-1", "ES-1.2"]`, `TRANS (sin ATWS) → ["E-0"]`, `TRANS (ATWS) → ["FR-S.1"]`, `INCIERTO → revisión humana`). Se prioriza cambiar a un **procedimiento firme distinto** (`tipo_cambio = "cambio_procedimiento"`); si ninguna combinación hasta `max_variables` lo alcanza, se reporta un cambio hacia **abstención** (`INCIERTO` / revisión humana, `tipo_cambio = "abstencion"`). Si `atws=True`, la regla determinista de 006 mantiene `FR-S.1` en paralelo y la narrativa lo aclara explícitamente.
- Q2: ¿Cómo se prueban combinaciones de más de dos variables sin explosión combinatoria sobre 26 sensores?  
  → A2: Búsqueda progresiva determinista por cardinalidad creciente `k = 1, 2, ..., max_variables` (`max_variables = 5` por defecto, configurable hasta `26`). Para `k = 1` se prueban las 26 variables y se ordenan según la ganancia de probabilidad hacia la familia objetivo; para `k = 2..5` se enumeran combinaciones sobre las `top_m = 6` candidatas más sensibles (`C(6,2)=15`, `C(6,3)=20`, `C(6,4)=15`, `C(6,5)=6`, total 56 combinaciones por familia objetivo, todas evaluadas en batch sobre `alpha = 0.1..1.0`); y para `k > 6` se prueban prefijos `top-k` ampliando el conjunto candidato.
- Q3: ¿De dónde salen los perfiles objetivo hacia los que se interpolan las variables?  
  → A3: Son promedios temporales `(30, 26)` por familia (`NORM`, `LOCA`, `TRANS`) calculados **exclusivamente** sobre las ventanas de las corridas listadas como `train` en `modelo.json`, previa verificación de no fuga con `explicabilidad.referencia.verificar_modelo`.
- Q4: ¿Qué instantes fijos se evalúan sobre el conjunto de prueba de PWR 3L?  
  → A4: Los mismos que `015-explicabilidad-shap`: `10 s` y `30 s` posteriores al inicio del evento en corridas de evento (`LOCA`, `LOCAC`, `ATWS`, `TRIP_OK`) y un instante fijo `t = 60 s` en corridas `NORM`.

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Explicación contrafáctica orientada a procedimiento EOP (Priority: P1)

Un operador o analista de seguridad nuclear recibe una recomendación de procedimiento EOP (p. ej. `E-1` / `ES-1.2` para `LOCA`, `E-0` para `TRANS` sin ATWS, `FR-S.1` para `ATWS` o sin procedimiento para `NORM` / `INCIERTO`) en un instante de operación y necesita saber **qué variables tendrían que cambiar y en qué magnitud física** para que el sistema recomiende otro procedimiento distinto.

**Why this priority**: Es la pregunta central del análisis contrafáctico: traducir la frontera de decisión del modelo en cambios comprensibles de sensores físicos y su efecto directo sobre la guía EOP recomendada.

**Independent Test**: Dada una ventana real o sintética de una corrida PWR 3L y un clasificador guardado de Etapa 1, invocar `MotorContrafactico.explicar(...)` y comprobar que devuelve las variables cambiadas, la fracción `alpha`, los deltas en unidades físicas del catálogo (`bar`, `°C`, `t/h`, `%`, `m`), el procedimiento original, el procedimiento contrafactual y una narrativa legible en español.

**Acceptance Scenarios**:
1. **Given** un instante donde la Etapa 1 recomienda `LOCA` (procedimiento `E-1, ES-1.2`), **When** se calcula la explicación contrafáctica, **Then** se identifican las variables y el porcentaje de desplazamiento hacia la clase objetivo que hacen que el clasificador recomiende otra familia cuyo procedimiento EOP sea distinto.
2. **Given** una explicación contrafáctica encontrada, **When** se vuelve a evaluar la ventana perturbada con las variables y la fracción reportadas, **Then** el procedimiento resultante coincide exactamente con `procedimiento_contrafactual`.
3. **Given** una corrida en régimen de fallo del disparo (`atws=True` de la regla 006), **When** se reporta la explicación, **Then** se advierte explícitamente que la regla determinista de ATWS (`FR-S.1`) prevalece en paralelo y el contrafactual aplica únicamente a la clasificación neural de familia.

---

### User Story 2 - Búsqueda en combinaciones de más de dos variables (`k > 2`) (Priority: P1)

Un evaluador de explicabilidad detecta que en escenarios nucleares multivariables (26 sensores altamente correlacionados en PWR 3L) cambiar 1 o 2 variables individuales rara vez basta para cruzar la frontera de decisión del recomendador, por lo que exige probar sistemáticamente **combinaciones de más de dos variables** (`k = 3, 4, ..., max_variables`, con `max_variables = 5` por defecto y configurable hasta `26`).

**Why this priority**: Es un requisito explícito de la actividad: superar la limitación del límite `k <= 2` y demostrar qué casos adicionales se resuelven al explorar tripletas, cuádruplas y quintetas.

**Independent Test**: Construir un modelo aditivo donde ningún subconjunto de 1 o 2 sensores supera el umbral de decisión, pero una combinación de `k = 3` sensores sí cambia el procedimiento; comprobar que con `max_variables = 2` no halla solución y con `max_variables = 5` sí encuentra la tripleta exacta.

**Acceptance Scenarios**:
1. **Given** un estado donde cambiar 1 o 2 variables no modifica el procedimiento recomendado, **When** se ejecuta la búsqueda con `max_variables >= 3`, **Then** el motor prueba combinaciones de `k = 3, 4, ...` variables seleccionadas por sensibilidad individual y reporta la combinación mínima que logra cambiar el procedimiento.
2. **Given** una evaluación completa sobre el conjunto de prueba, **When** se genera el resumen comparativo, **Then** se reporta explícitamente la cobertura obtenida con `k <= 2` frente a `k <= max_variables` y el desglose de soluciones por cardinalidad (`k = 1`, `k = 2`, `k >= 3`).

---

### User Story 3 - Cero fuga de información, causalidad estricta y honestidad ante abstención o no hallazgo (Priority: P1)

Un auditor de calidad exige que los perfiles de referencia hacia los cuales se interpolan los sensores provengan **exclusivamente del conjunto de entrenamiento**, que la explicación en el instante `t` jamás use datos posteriores a `t`, y que cuando no exista cambio firme o solo se alcance el estado de abstención (`INCIERTO`), se reporte honestamente sin forzar falsos contrafactuales.

**Why this priority**: Garantiza cumplimiento estricto de los Principios I, II y III de la Constitución del proyecto.

**Independent Test**: Verificar que intentar construir perfiles con un `modelo.json` que mezcle corridas de prueba y entrenamiento lanza `ErrorFuga`, que modificar filas futuras `> t` no altera el resultado en `t`, y que un estado inmutable reporta `encontrado = False`.

**Acceptance Scenarios**:
1. **Given** un modelo guardado y el dataset PWR 3L, **When** se calculan los perfiles medios por familia `(30, 26)`, **Then** solo intervienen las corridas listadas en `corridas["train"]` y se valida previamente con `verificar_modelo`.
2. **Given** una serie perturbada después del instante `t`, **When** se recalcula la explicación en `t`, **Then** el diccionario resultante es idéntico bit a bit.
3. **Given** una búsqueda donde ninguna combinación logra otro procedimiento firme dentro de `k <= max_variables` y `alpha <= 1.0`, **When** la combinación logra cruzar hacia `INCIERTO` (revisión humana), **Then** se reporta con `tipo_cambio = "abstencion"`; y si ni siquiera sale de la predicción actual, se reporta `encontrado = False`.

---

### User Story 4 - Evaluación reproducible sobre prueba y CLI `explicar-contrafacticos` (Priority: P2)

El equipo ejecuta el comando `explicar-contrafacticos` para evaluar todos los instantes fijos de las corridas de prueba (`10 s` y `30 s` tras el inicio del evento; `t = 60 s` en `NORM`) y publicar atómicamente `contrafacticos.json`, `contrafacticos.txt` y `contrafacticos.csv`.

**Why this priority**: Permite integrar el módulo en los flujos reproducibles de Fase 4 y comparar métricas cuantitativas en CPU.

**Independent Test**: Ejecutar `explicar-contrafacticos --max-variables 5` sobre datos sintéticos y reales y comprobar código de salida `0`, creación atómica de los 3 artefactos, aviso consultivo visible y determinismo entre dos ejecuciones.

**Acceptance Scenarios**:
1. **Given** datos válidos y modelo Etapa 1 guardado, **When** se ejecuta `explicar-contrafacticos`, **Then** publica atómicamente `contrafacticos.json`, `contrafacticos.txt` y `contrafacticos.csv` con código `0`.
2. **Given** ausencia de PyTorch o datos/modelos inválidos, **When** se ejecuta `explicar-contrafacticos`, **Then** devuelve código `3` (sin PyTorch) o `1` (error de datos/modelos).

---

### Edge Cases

- Si una familia no tiene muestras en entrenamiento (p. ej. si algún reparto careciera de `NORM` o `TRANS`), se omite como perfil destino y se documenta si no hay perfiles candidatos disponibles (`razon_no_encontrado = "sin_perfiles_objetivo"`).
- Si la ventana disponible hasta el instante `t` es inferior a 30 s, se aplica el mismo relleno causal que el clasificador de Etapa 1 y los perfiles objetivo se recortan o alinean consistentemente con los últimos `VENTANA_S` pasos.
- Si una combinación requiere `k` mayor al número de variables candidatas o hay empate entre combinaciones del mismo tamaño `k`, el desempate es determinista: menor `alpha` necesario y orden lexicográfico de índices de variables.
- Si el clasificador ya recomienda `INCIERTO` en el instante evaluado, se buscan cambios que lleven a un procedimiento EOP firme (`NORM`, `LOCA` o `TRANS`).
- Si un sensor carece de ruido o unidad documentada en el catálogo, la narrativa lo declara explícitamente sin inventar unidades.

---

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: El sistema MUST operar exclusivamente sobre el dominio PWR 3L (26 variables medibles en sala de control) reutilizando el clasificador guardado de Etapa 1 (`clasificador_etapa1`) y la tabla de mapeo EOP (`mapeo_eop`), sin modificar ningún paquete existente de `src/`.
- **FR-002**: El sistema MUST construir los perfiles de referencia `(30, 26)` por familia (`NORM`, `LOCA`, `TRANS`) exclusivamente a partir de las corridas de entrenamiento listadas en `modelo.json`, validando ausencia de fuga mediante `verificar_modelo`.
- **FR-003**: El motor MUST responder qué variables tendrían que cambiar y en qué magnitud física (`valor_original`, `valor_contrafactual`, `delta`, `unidad`) para que el sistema recomiende otro procedimiento EOP distinto del actual.
- **FR-004**: El motor MUST priorizar cambios hacia otro procedimiento EOP firme (`cambio_procedimiento`), usando como respaldo explícito el paso a abstención (`abstencion`: `INCIERTO` / revisión humana) cuando ninguna combinación alcance otra clase con confianza $\ge 0.80$.
- **FR-005**: El motor MUST explorar combinaciones de cardinalidad creciente `k = 1, 2, 3, ..., max_variables`, probando explícitamente combinaciones de **más de dos variables** (`max_variables = 5` por defecto, configurable entre `1` y `26`).
- **FR-006**: La búsqueda por combinación MUST clasificar primero las variables según su sensibilidad individual hacia cada familia objetivo y explorar combinaciones de `k >= 2` entre las `top_m` candidatas más influyentes (por defecto `6`, ajustable según `max_variables`), evaluando fracciones de interpolación `alpha` en pasos configurables (por defecto `0.10` de `0.10` a `1.00`).
- **FR-007**: Cada contrafactual reportado MUST estar verificado mediante una re-evaluación real de la ventana perturbada sobre el modelo cargado y `mapeo_eop.procedimiento`.
- **FR-008**: La explicación en el instante `t` MUST ser estrictamente causal (solo usar filas con tiempo `<= t`).
- **FR-009**: Toda narrativa contrafáctica MUST redactarse en español claro citando nombres de sensores, unidades del catálogo (`explicabilidad.catalogo`), valores iniciales/contrafactuales y el procedimiento anterior y nuevo, además de aclarar el comportamiento en paralelo de la regla ATWS cuando corresponda.
- **FR-010**: La evaluación sobre el conjunto de prueba MUST inspeccionar los instantes fijos (`10 s` y `30 s` tras el inicio del evento en eventos; `t = 60 s` en `NORM`), desglosar resultados por `k = 1`, `k = 2` y `k >= 3`, y comparar cuantitativamente la cobertura de `k <= 2` frente a `k <= max_variables`.
- **FR-011**: La evaluación MUST registrar el tiempo de cálculo por diagnóstico (mediana y p95 en milisegundos) y reportar honestamente los casos no resueltos sin forzar respuestas.
- **FR-012**: El sistema MUST incluir el aviso consultivo obligatorio (Principio I) indicando que el contrafactual describe qué tendría que ver el modelo para cambiar su recomendación, sin constituir una orden operativa ni reemplazo de protección.
- **FR-013**: El sistema MUST exponer el comando de consola `explicar-contrafacticos` que publique atómicamente `contrafacticos.json`, `contrafacticos.txt` y `contrafacticos.csv`, retornando códigos `0`, `1` o `3`, de forma determinista.
- **FR-014**: El sistema MUST contar con una suite completa de pruebas unitarias y de integración en `tests/contrafacticos/` sin causar regresiones en el repositorio.

### Key Entities

- **Perfil de Familia**: Tensor `(30, 26)` en espacio escalado y físico que representa el comportamiento medio en `train` de `NORM`, `LOCA` o `TRANS`.
- **Cambio de Variable**: Descripción física del desplazamiento aplicado a un sensor (`variable`, `nombre`, `unidad`, `valor_inicial_ventana`, `valor_final_ventana`, `delta_final`, `valor_contrafactual_final`).
- **Explicación Contrafáctica**: Resultado completo para un instante con procedimiento original, procedimiento contrafactual, `tipo_cambio`, número `k` de variables combinadas, fracción `alpha`, lista de cambios, verificación y narrativa.

---

## Success Criteria *(mandatory)*

- **SC-001**: El 100 % de las explicaciones con `encontrado = True` cambian efectivamente la recomendación de procedimiento al re-evaluar la ventana perturbada.
- **SC-002**: El motor resuelve casos multivariables donde cambiar 1 o 2 variables no basta (`k >= 3`), y el reporte cuantifica la cobertura adicional obtenida frente a `k <= 2`.
- **SC-003**: Cero fuga de datos (validado por `verificar_modelo` y uso exclusivo de `train`) y causalidad estricta comprobadas mediante pruebas automáticas.
- **SC-004**: Dos ejecuciones idénticas producen exactamente el mismo `contrafacticos.json` (excluyendo métricas de latencia dependientes de la máquina, o idéntico en contenido funcional y determinista) y el mismo `contrafacticos.csv`.
- **SC-005**: La evaluación completa sobre prueba en PWR 3L real finaliza en menos de 2 minutos en CPU y sin modificar ningún archivo en otros paquetes de `src/`.
