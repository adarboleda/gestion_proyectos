# Feature Specification: Explicabilidad local con SHAP y respaldo por oclusión para PWR 3L

**Feature Branch**: `015-explicabilidad-shap`

**Created**: 2026-12-14

**Status**: Draft

**Input**: User description: "Explicabilidad local con SHAP (responsable Abner Arboleda) para el sistema consultivo IANuclear en PWR 3L. Para cada diagnóstico que emite el sistema en un instante (la familia del evento de la Etapa 1 y, cuando es LOCA, la rama caliente o fría de la Etapa 2), indicar qué sensores lo justifican, con una frase legible para el operador en unidades físicas (por ejemplo, la presión del primario cayó X bar en los últimos Y s). La atribución local se calcula con SHAP. Incluir un método de respaldo por oclusión que se use cuando SHAP no esté disponible o falle, y que permita contrastar ambos métodos. La explicación es consultiva y nunca sustituye al diagnóstico ni a la regla de ATWS. Sin fuga de datos y reproducible."

## Clarifications

### Session 2026-12-14

- Q: ¿En qué instantes de las corridas de prueba se evalúan las explicaciones? → A: Fijos: 10 s y 30 s después del inicio del evento en cada corrida de evento y un instante fijo de operación normal (t = 60 s) en NORM.
- Q: ¿Con qué valor de referencia se neutraliza un sensor en la oclusión (y se toma de fondo en SHAP)? → A: La mediana de cada sensor en las corridas NORM de entrenamiento (operación normal típica); ocluir un sensor equivale a «se comporta como en normalidad».
- Q: ¿Cómo se tratan los sensores redundantes de los lazos A y B? → A: Separados, como los ve el modelo; si A y B de un par aparecen juntos entre los 3 primeros, la frase lo indica.
- Q: ¿Cómo se agrega el aporte de SHAP de una variable sobre los 30 s de la ventana? → A: Suma firmada de sus aportes en los pasos de la ventana, que conserva la aditividad de SHAP (suma de aportes = salida − base) y el signo.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Explicar con sensores y una frase en unidades físicas el diagnóstico de la Etapa 1 (Priority: P1)

Un operador (o el analista que revisa una corrida) recibe el diagnóstico de la familia del evento en un instante (operación normal, LOCA o transitorio con disparo). Para ese diagnóstico obtiene los sensores que más lo justifican, ordenados por su aporte, y por cada uno una frase legible en unidades físicas que dice qué hizo el sensor en la ventana que vio el modelo (por ejemplo, «la presión del primario (P) bajó 12,3 bar en los últimos 30 s, de 158,2 a 145,9 bar») y hacia qué familia empuja ese comportamiento.

**Why this priority**: Es el entregable de la tarea. Un diagnóstico sin explicación no se puede verificar contra lo que el operador ve en sala de control, y la Etapa 1 es el diagnóstico que activa todo lo demás.

**Independent Test**: Con el clasificador de Etapa 1 guardado y una corrida de prueba conocida, pedir la explicación en un instante posterior al inicio del evento y comprobar que lista los sensores con su aporte, que las frases usan las unidades del catálogo de sensores y que los valores citados coinciden con los datos de la corrida.

**Acceptance Scenarios**:

1. **Given** un instante en que la Etapa 1 recomienda LOCA, **When** se pide la explicación, **Then** se devuelven hasta 3 sensores con mayor aporte positivo a favor de LOCA, cada uno con su aporte numérico y una frase en unidades físicas del catálogo (bar, °C, t/h, %, m).
2. **Given** un instante en que la Etapa 1 recomienda NORM, **When** se pide la explicación, **Then** la frase dice que ningún sensor se aparta de su comportamiento normal de forma relevante, o nombra los sensores que más sostienen la normalidad, sin inventar una desviación.
3. **Given** un instante en que la Etapa 1 se abstiene (INCIERTO), **When** se pide la explicación, **Then** se indica explícitamente que no hay diagnóstico firme y se muestran los sensores que empujan hacia las dos familias más probables, sin presentar ninguna como confirmada.
4. **Given** cualquier explicación, **When** se revisa, **Then** incluye de forma visible el aviso consultivo y declara que los sensores listados explican la decisión del modelo, no la causa física del evento.

---

### User Story 2 - Explicar el diagnóstico de la Etapa 2 (rama caliente o fría) (Priority: P1)

Cuando la Etapa 1 diagnostica LOCA y la Etapa 2 decide entre rama caliente (LOCA) y rama fría (LOCAC), el operador obtiene la misma explicación: qué canales de entrada justifican esa rama, con una frase en unidades físicas.

**Why this priority**: Sin ella, la mitad del diagnóstico de LOCA queda sin justificación. La Etapa 2 usa pocos canales (desviación pico de PWR y de PWNT), por lo que la explicación debe decir con claridad cuál de los dos pesó y cuánto subió.

**Independent Test**: Con el clasificador de Etapa 2 guardado y corridas LOCA y LOCAC de prueba, pedir la explicación y comprobar que, cuando la familia no es LOCA, no se explica nada («no aplica»), y que cuando sí lo es se listan los canales con su aporte y una frase en unidades físicas.

**Acceptance Scenarios**:

1. **Given** un diagnóstico de Etapa 2 distinto de INCIERTO, **When** se pide la explicación, **Then** se listan los canales de entrada con su aporte a favor de la rama decidida y una frase por canal que cita la desviación pico en la unidad del canal.
2. **Given** que la Etapa 1 no diagnostica LOCA, **When** se pide la explicación de la Etapa 2, **Then** se responde «no aplica» sin ejecutar ningún cálculo de atribución.
3. **Given** un diagnóstico INCIERTO de la Etapa 2, **When** se pide la explicación, **Then** se declara la abstención y se muestran los aportes hacia cada rama sin confirmar ninguna.

---

### User Story 3 - Método de respaldo por oclusión y contraste con SHAP (Priority: P1)

Cuando SHAP no esté disponible (la biblioteca no está instalada) o falle al calcular un diagnóstico, el sistema calcula la explicación con un método de oclusión: neutraliza un sensor a la vez (lo reemplaza por su comportamiento de referencia de operación normal) y mide cuánto cae la confianza en el diagnóstico. La explicación sale con el mismo formato, indicando qué método se usó y por qué. El analista también puede calcular ambos métodos sobre el mismo diagnóstico para contrastar qué tanto coinciden.

**Why this priority**: Una explicación que falla justo cuando se necesita no sirve. El respaldo garantiza explicación siempre, y el contraste entre dos métodos independientes es la única comprobación de fidelidad posible sin etiquetas de «sensor correcto».

**Independent Test**: Simular la ausencia de SHAP (o un fallo forzado) y comprobar que la explicación se entrega por oclusión, con la causa del cambio registrada; luego calcular ambos métodos sobre las mismas corridas de prueba y comprobar que el reporte contiene la coincidencia entre ambos.

**Acceptance Scenarios**:

1. **Given** que SHAP no está instalado, **When** se pide una explicación, **Then** se entrega por oclusión con el mismo formato, indicando «método: oclusión (respaldo), motivo: SHAP no disponible».
2. **Given** que SHAP falla con un error en un diagnóstico, **When** se pide la explicación, **Then** ese diagnóstico se explica por oclusión, se registra el error, y el resto de los diagnósticos no se ven afectados.
3. **Given** el mismo diagnóstico explicado con ambos métodos, **When** se contrastan, **Then** el reporte da el acuerdo entre sus rankings de sensores (cuántos de los 3 primeros coinciden) y la correlación entre sus aportes.
4. **Given** la oclusión de un sensor, **When** se reemplaza su valor, **Then** el reemplazo usa solo un valor de referencia obtenido de las corridas de entrenamiento, nunca de la corrida que se explica ni de datos posteriores al instante.

---

### User Story 4 - Medir cuán fieles y consistentes son las explicaciones con datos reales (Priority: P2)

El analista corre una evaluación sobre las corridas de prueba que el modelo nunca vio y obtiene, por método y por etapa: qué sensores aparecen con más frecuencia como justificación de cada familia, cuán fiel es la explicación (si quitar los sensores señalados baja la confianza más que quitar sensores al azar), cuánto coinciden SHAP y oclusión, y cuánto tarda cada explicación. Los resultados negativos se reportan igual que los positivos.

**Why this priority**: Sin medir, «explicable» es una afirmación. Es P2 porque las historias 1 a 3 ya entregan la explicación; esta historia dice si se puede confiar en ella.

**Independent Test**: Ejecutar la evaluación sobre un conjunto pequeño de corridas sintéticas con un sensor deliberadamente decisivo y comprobar que ese sensor encabeza el ranking con ambos métodos; luego correrla sobre las corridas reales de prueba y comprobar que se publican las tablas completas.

**Acceptance Scenarios**:

1. **Given** las corridas de prueba y los modelos guardados, **When** se evalúa, **Then** se publica por familia y por método la frecuencia con que cada sensor queda entre los primeros (3 en la Etapa 1, 1 en la Etapa 2) y su aporte medio.
2. **Given** las mismas explicaciones, **When** se mide la fidelidad, **Then** se reporta la caída de confianza al ocluir los k sensores señalados (k = 3 en la Etapa 1, k = 1 en la Etapa 2) frente a la caída al ocluir k sensores elegidos al azar (con semilla fija), y se declara si la explicación supera al azar o no.
3. **Given** que un sensor señalado como decisivo para LOCA no tiene sentido físico para el operador, **When** se publica el reporte, **Then** el hallazgo se declara como limitación, sin ocultarlo ni ajustarlo.
4. **Given** dos ejecuciones con la misma semilla y los mismos datos, **When** se comparan, **Then** las tablas publicadas son idénticas.

---

### Edge Cases

- **Ventana corta al inicio de la corrida**: con menos de 30 s de datos el modelo ve lo disponible desde t = 0; la frase cita el tramo real (por ejemplo, «en los últimos 12 s») y no uno más largo.
- **Sensor sin cambio relevante**: si la variación en la ventana es menor que el ruido documentado del sensor, la frase no dice que «subió» o «bajó»; dice que se mantuvo estable.
- **Sensor sin unidad documentada**: la frase cita el valor sin unidad y lo declara, en lugar de inventar una.
- **Sensores redundantes correlacionados** (lazos A y B, por ejemplo THA/THB): el aporte puede repartirse entre ellos; la explicación nombra cada uno y no los fusiona sin avisar.
- **Aportes casi nulos** (todos por debajo de un mínimo): se declara que ningún sensor se destaca, en vez de listar el «primero» de forma arbitraria.
- **Serie con valores no finitos o forma inesperada**: se rechaza con un error claro, igual que los clasificadores.
- **SHAP tarda demasiado o agota recursos**: se aplica el respaldo por oclusión y se registra el motivo.
- **Familia ATWS**: la explicación de la Etapa 1 para TRANS describe lo que ve el modelo; la decisión de la regla de ATWS (006) tiene su propia condición explícita y no se reemplaza ni se contradice.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: El sistema MUST producir, para cada diagnóstico de Etapa 1 en un instante, la lista de hasta 3 sensores con mayor aporte a favor de la familia recomendada, con su aporte numérico firmado; solo se listan los sensores con aporte positivo de al menos 0,01 (en probabilidad), y si ninguno lo alcanza, la explicación MUST declarar que ningún sensor se destaca.
- **FR-002**: El sistema MUST producir, para cada diagnóstico de Etapa 2 que no sea «no aplica», la lista de los 2 canales de entrada (PWR y PWNT) con su aporte firmado a favor de la rama decidida y una frase por canal. El canal de mayor aporte es el primero para fidelidad y acuerdo.
- **FR-003**: Cada sensor señalado MUST ir acompañado de una frase en español, legible para el operador, que cite magnitudes en las unidades físicas del catálogo de sensores (bar, °C, t/h, %, m), el valor inicial y final en la ventana vista por el modelo, y hacia qué clase empuja.
- **FR-004**: Las frases MUST usar solo valores calculados de los datos de la ventana vista por el modelo y solo unidades documentadas en el catálogo; si no hay unidad documentada, MUST decirlo.
- **FR-004a**: En la Etapa 1, la frase distingue «subió», «bajó» o «se mantuvo estable» según el ruido documentado de cada sensor. En la Etapa 2, los canales son desviaciones pico y no tienen ruido documentado: la frase cita siempre el valor del pico y su nivel en %, sin esa distinción.
- **FR-005**: La atribución local MUST calcularse con SHAP como método principal, sobre el mismo modelo guardado y con las mismas entradas escaladas que usa el clasificador.
- **FR-005a**: El aporte de un sensor MUST ser un único valor firmado que agrupa todos los pasos de la ventana vista por el modelo (la ventana completa del sensor se trata como una unidad), de modo que la suma de los aportes de todos los sensores más el valor base sea igual a la probabilidad de la clase explicada (aditividad, con tolerancia numérica documentada).
- **FR-006**: El sistema MUST ofrecer un método de oclusión como respaldo: reemplaza un sensor a la vez (en toda la ventana) por su valor de referencia, la mediana del sensor en las corridas NORM de entrenamiento, y mide la caída de la probabilidad de la clase diagnosticada.
- **FR-006a**: Los sensores de los lazos A y B MUST explicarse por separado, como los recibe el modelo; si ambos de un par redundante aparecen entre los 3 primeros, la frase MUST indicarlo.
- **FR-007**: El sistema MUST usar el respaldo por oclusión, con el mismo formato de salida, cuando SHAP no esté instalado o falle en un diagnóstico, y MUST registrar el método usado y el motivo del cambio.
- **FR-008**: El sistema MUST permitir calcular ambos métodos sobre el mismo diagnóstico y reportar su acuerdo (coincidencia de los k primeros sensores, con k = 3 en la Etapa 1 y k = 1 en la Etapa 2, y correlación de los aportes).
- **FR-009**: La explicación en un instante `t` MUST usar solo datos con tiempo menor o igual a `t`; los valores de referencia y los datos de fondo de SHAP MUST salir solo de las corridas de entrenamiento del reparto de 004, y los modelos y escaladores MUST ser los guardados por 005 y 009 sin reentrenarlos.
- **FR-010**: Cuando el diagnóstico es INCIERTO, la explicación MUST declararlo y no presentar ninguna clase como confirmada; cuando la Etapa 2 es «no aplica», MUST responder «no aplica» sin calcular atribuciones.
- **FR-011**: Toda explicación y todo reporte MUST incluir de forma visible el aviso consultivo y la aclaración de que los sensores señalados explican la decisión del modelo, no la causa física del evento ni sustituyen la lógica de protección ni la regla de ATWS.
- **FR-012**: Una evaluación sobre las corridas de prueba MUST publicar, por etapa, familia y método: frecuencia con que cada sensor queda entre los primeros (3 en la Etapa 1, 1 en la Etapa 2), aporte medio, fidelidad frente al azar, acuerdo entre métodos y tiempo por explicación (mediana y percentil 95).
- **FR-013**: La evaluación MUST reportar los resultados negativos (explicaciones que no superan al azar, desacuerdo entre métodos, sensores sin sentido físico) sin ajustar el modelo ni el criterio para mejorarlos.
- **FR-014**: Las salidas MUST publicarse de forma atómica y, salvo los tiempos de ejecución (que dependen de la máquina y se publican aparte), MUST ser idénticas entre dos ejecuciones con la misma semilla y los mismos datos.
- **FR-015**: El sistema MUST rechazar, con un mensaje claro, series con forma inesperada, valores no finitos o menos filas que el mínimo del clasificador, igual que los clasificadores de 005 y 009.
- **FR-016**: El sistema MUST dejar de depender de SHAP para funcionar: sin la biblioteca, todas las funciones de explicación y la evaluación siguen disponibles por oclusión y lo declaran.

### Key Entities

- **Diagnóstico explicado**: el diagnóstico de una etapa en un instante (etapa, instante, clase recomendada, probabilidades, abstención) al que se le adjunta su explicación.
- **Aporte de sensor**: valor firmado que dice cuánto empuja un sensor (o canal) el diagnóstico hacia una clase, con el método que lo calculó.
- **Frase explicativa**: texto en español para el operador con el sensor, su cambio en la ventana en unidades físicas, el valor inicial y final y la clase hacia la que empuja.
- **Catálogo de sensores**: nombre, descripción, unidad y ruido documentado de cada una de las 26 variables medibles de PWR 3L, tomado de la documentación del dataset.
- **Valores de referencia**: comportamiento de operación normal de cada sensor, calculado solo con corridas de entrenamiento, que se usa como fondo de SHAP y como reemplazo en la oclusión.
- **Reporte de evaluación de explicaciones**: tablas por etapa, familia y método con frecuencia de sensores, fidelidad frente al azar, acuerdo entre métodos, tiempos y limitaciones.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: El 100 % de los diagnósticos de las corridas de prueba evaluadas que no son «no aplica» salen con explicación: sensores con aporte numérico y una frase por sensor en unidades físicas del catálogo (verificado por prueba automática sobre los instantes evaluados).
- **SC-002**: Con SHAP deshabilitado o con un fallo forzado, el 100 % de las explicaciones se entregan por oclusión con el mismo formato, indicando método y motivo.
- **SC-003**: Los valores citados en cada frase coinciden con los datos de la ventana (diferencia nula salvo el redondeo mostrado) en el 100 % de las explicaciones de prueba.
- **SC-004**: Con una corrida sintética en que un solo sensor define la familia, ese sensor encabeza el ranking con ambos métodos.
- **SC-005**: Sobre las corridas reales de prueba se publica, por etapa, familia y método, la frecuencia de sensores entre los 3 primeros, y se informa si la fidelidad supera al azar, con el resultado reportado tal como salga, favorable o no.
- **SC-006**: Se reporta el acuerdo entre SHAP y oclusión (coincidencia de los 3 primeros sensores y correlación de aportes) sobre el mismo conjunto de diagnósticos; no se fija un umbral previo, pues no hay antecedente de qué acuerdo es razonable.
- **SC-007**: Se reporta, por método, el tiempo mediano y el percentil 95 por explicación sobre las corridas de prueba; la meta de latencia del ciclo completo pertenece a la funcionalidad 013.
- **SC-008**: Dos ejecuciones con la misma semilla producen tablas idénticas (salvo el archivo de tiempos), y la evaluación se regenera con un solo comando documentado.

## Assumptions

- Los modelos explicados son los guardados por 005 (`modelos/etapa1`) y 009 (`modelos/etapa2`); esta funcionalidad no los reentrena ni los modifica. Si no existen, se regeneran con sus comandos documentados.
- Las 26 variables medibles y sus unidades salen del catálogo de sensores de la documentación experta del dataset (`respuesta_experta_fase5/Phase5_feedback_answers.md`): P y presiones en bar, temperaturas en °C, caudales en t/h, niveles y potencias en %, nivel de la vasija en m, RM1 en unidades de PCTRAN. Los canales de la Etapa 2 (PWR y PWNT) se expresan en %: PWNT figura así en el catálogo y PWR (potencia térmica) está documentada en % en la funcionalidad 009. Si alguna variable no tuviera unidad documentada, la frase lo declara.
- «Sensor que justifica el diagnóstico» significa que su comportamiento en la ventana contribuye a la decisión del modelo, no que sea la causa física del evento.
- El número de sensores mostrados es 3 por defecto; el umbral de «cambio relevante» se toma del ruido documentado de cada sensor.
- Los instantes evaluados sobre las corridas de prueba son 10 s y 30 s después del inicio del evento (corridas LOCA, LOCAC, ATWS y TRIP_OK) y t = 60 s en las corridas NORM; el instante de inicio del evento es el que ya usan 005 y 008.
- La regla de ATWS (006) tiene su condición explícita y queda fuera: esta funcionalidad no la explica ni la modifica.
- El estimador térmico (012) y el mapeo EOP (014) quedan fuera; la explicación de sus salidas sería otra funcionalidad.
- La biblioteca SHAP es una dependencia opcional del proyecto: sin ella, el respaldo por oclusión cubre todo el alcance.
- El texto de las frases es una propuesta de redacción, pendiente de validar con la experta, igual que las tablas de 014.
