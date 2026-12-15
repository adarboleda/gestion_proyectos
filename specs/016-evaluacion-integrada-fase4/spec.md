# Feature Specification: Evaluación integrada de la Fase 4 y documentación para PWR 3L

**Feature Branch**: `016-evaluacion-integrada-fase4`

**Created**: 2026-12-14

**Status**: Draft

**Input**: User description: "Evaluación integrada de la Fase 4 y documentación (responsable Abner Arboleda) para el sistema consultivo IANuclear en PWR 3L. Ejecutar el asistente de la Fase 4 sobre todo el conjunto de prueba: para cada corrida y cada instante evaluado, el diagnóstico de la Etapa 1 y, cuando es LOCA, el de la Etapa 2; la decisión de la regla de ATWS; el procedimiento de emergencia recomendado y las alertas térmicas posteriores al disparo; y la explicación de qué sensores justifican el diagnóstico. Guardar las recomendaciones y las explicaciones de cada corrida y documentar los resultados y las limitaciones, también los desfavorables, en el README y en el entregable. La salida es consultiva y nunca sustituye la regla de ATWS ni al operador. Sin fuga de datos y reproducible."

## Clarifications

### Session 2026-12-14

- Q: ¿En qué instantes se arma y guarda la recomendación y en cuáles se calcula la explicación? → A: La recomendación se arma en cada segundo de cada corrida de prueba (línea de tiempo causal, como en 008); la explicación se calcula en los instantes fijos de 015 (+10 s y +30 s desde el inicio del evento y t = 60 s en NORM).
- Q: ¿Cómo entra la decisión de la regla de ATWS en un instante t? → A: De forma causal: solo cuenta la decisión que la regla ya había emitido con datos hasta t; antes de ese segundo no se recomienda el procedimiento de ATWS.
- Q: ¿Qué metas se declaran cumplidas o no cumplidas? → A: Las de 008 y 009 medidas sobre la recomendación integrada: diagnóstico firme y correcto en ≤ 10 s desde la falla, ATWS reconocido en ≤ 3 s desde la demanda de disparo y 0 errores con confianza alta.
- Q: ¿Cómo se juzgan las alertas térmicas? → A: Se contrastan con las que saldrían usando los DNBR y PCT reales del simulador y los mismos límites (aciertos, falsas alarmas y omisiones por corrida), y se comprueba además que no haya alertas en NORM ni antes de la demanda.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Ejecutar el asistente sobre todo el conjunto de prueba y guardar las recomendaciones (Priority: P1)

El analista del proyecto ejecuta el asistente completo de la Fase 4 sobre todas las corridas del conjunto de prueba y obtiene, para cada corrida y cada segundo de su serie (la línea de tiempo), una recomendación integrada: la familia del evento que diagnostica la Etapa 1, la rama (caliente o fría) que decide la Etapa 2 cuando la familia es LOCA, la decisión de la regla de ATWS, el procedimiento de emergencia recomendado y las alertas térmicas posteriores al disparo. Todo queda guardado en archivos que se pueden abrir y revisar sin volver a ejecutar nada.

**Why this priority**: Es el núcleo de la tarea. Hasta ahora cada pieza de la Fase 4 (diagnóstico, regla de ATWS, procedimiento y alertas, explicación) se midió por separado; sin una corrida integrada no se sabe qué ve realmente el operador cuando todas funcionan juntas.

**Independent Test**: Con los modelos y los datos reales de PWR 3L disponibles, ejecutar el asistente y comprobar que hay una recomendación guardada por cada corrida de prueba y cada segundo, con todos sus componentes o con el motivo de por qué un componente no aplica.

**Acceptance Scenarios**:

1. **Given** el conjunto de prueba completo, **When** se ejecuta el asistente, **Then** se guarda un registro por cada corrida de prueba y cada segundo de su serie, y el número de registros coincide con el esperado (ninguna corrida ni segundo omitido).
2. **Given** un instante en que la Etapa 1 diagnostica LOCA, **When** se arma la recomendación, **Then** el registro incluye la rama decidida por la Etapa 2 y el procedimiento recomendado según la tabla fija de procedimientos.
3. **Given** un instante en que la Etapa 1 diagnostica una familia distinta de LOCA, **When** se arma la recomendación, **Then** la rama de la Etapa 2 figura como «no aplica» y no se calcula nada para ella.
4. **Given** un instante en que la Etapa 1 se abstiene (INCIERTO), **When** se arma la recomendación, **Then** no se recomienda ningún procedimiento y el registro marca revisión humana.
5. **Given** una corrida con demanda de disparo, **When** se arma la recomendación en un instante posterior a la demanda, **Then** el registro incluye las alertas térmicas ocurridas desde la demanda hasta ese instante; en un instante anterior a la demanda no incluye ninguna.
6. **Given** cualquier registro, **When** se revisa, **Then** declara de forma visible que es una recomendación consultiva y que la decisión de la regla de ATWS no es modificada por el resto del asistente.
7. **Given** una corrida ATWS, **When** se arma la recomendación en un segundo anterior a aquel en que la regla emite su decisión, **Then** no se recomienda el procedimiento de ATWS en ese segundo, y sí desde el segundo en que la regla lo emite.

---

### User Story 2 - Guardar la explicación junto a cada recomendación (Priority: P1)

Para cada instante explicado (los instantes fijos de la evaluación), el analista encuentra junto a la recomendación la explicación de qué sensores justifican el diagnóstico, con la frase legible en unidades físicas, el método con el que se calculó (SHAP o el respaldo por oclusión) y el motivo si se usó el respaldo. Así puede leer la recomendación y su porqué en el mismo lugar y comprobar los valores citados contra los datos de la corrida.

**Why this priority**: La confianza del operador depende de entender el porqué. La explicación ya existe como pieza independiente, pero solo es útil si queda asociada a la recomendación exacta que justifica.

**Independent Test**: Tomar cualquier instante explicado de la salida y comprobar que contiene la explicación del mismo diagnóstico, que los sensores y valores citados coinciden con los datos de la corrida en ese instante y que el método usado está indicado.

**Acceptance Scenarios**:

1. **Given** un registro con diagnóstico firme, **When** se revisa, **Then** incluye los sensores que lo justifican, con su aporte y su frase en unidades físicas.
2. **Given** un registro con diagnóstico no firme (INCIERTO o UNCERTAIN), **When** se revisa, **Then** la explicación declara que no hay diagnóstico firme y no presenta ninguna clase como confirmada.
3. **Given** que SHAP no está disponible o falla en un diagnóstico, **When** se guarda la explicación, **Then** se guarda la de oclusión con el motivo, y el resto de los registros no se ven afectados.
4. **Given** una recomendación y su explicación, **When** se comparan, **Then** la clase explicada es la que diagnostica el asistente en ese mismo instante.
5. **Given** un segundo de la línea de tiempo que no es un instante explicado, **When** se revisa, **Then** el registro dice que la explicación no se calculó en ese segundo, sin dejar el campo vacío.

---

### User Story 3 - Resumen de resultados frente a la clase real, también los desfavorables (Priority: P1)

El analista obtiene un resumen que compara lo que el asistente recomendó con lo que ocurrió realmente en cada corrida de prueba: cuántos diagnósticos fueron firmes y correctos, cuántos fueron abstenciones, cuántos fueron errores con confianza alta, si la regla de ATWS reconoció los ATWS y no dio falsas alarmas, si el procedimiento recomendado coincide con el esperado para la clase real, y qué alertas térmicas se emitieron y cuántas coinciden con las que darían las curvas reales del simulador. Cada número se da con su definición exacta y su denominador, y las metas no cumplidas se reportan igual que las cumplidas.

**Why this priority**: Sin comparar con la clase real, las recomendaciones guardadas no dicen si el asistente sirve. La honestidad sobre lo que no sale bien es obligatoria para el proyecto y es lo que el docente y el equipo van a leer.

**Independent Test**: Ejecutar el resumen sobre las corridas de prueba y comprobar a mano, para al menos una corrida de cada clase, que los conteos coinciden con los registros guardados.

**Acceptance Scenarios**:

1. **Given** los registros de todas las corridas de prueba, **When** se resume, **Then** para cada familia real se informa cuántos segundos fueron diagnosticados correctamente, cuántos con abstención y cuántos con un error de confianza alta, y los tres suman el total de segundos con diagnóstico.
2. **Given** las corridas ATWS y las no ATWS de prueba, **When** se resume, **Then** se informa cuántos ATWS reconoció la regla y cuántas falsas alarmas dio, sin que el resumen cambie esas decisiones.
3. **Given** la clase real de cada corrida, **When** se compara con el procedimiento recomendado, **Then** se informa en cuántos segundos el procedimiento coincide con el esperado para esa clase, en cuántos no se recomendó ninguno y en cuántos fue distinto.
4. **Given** una meta no cumplida o un resultado desfavorable, **When** se arma el resumen, **Then** aparece con el mismo detalle que uno favorable y se marca como no cumplido.
5. **Given** que hay pocas corridas de prueba, **When** se informan proporciones, **Then** se acompañan del número de corridas y se avisa de que son orientativas, no estadísticas.
6. **Given** las metas heredadas de 008 y 009 (diagnóstico firme y correcto en ≤ 10 s desde la falla, ATWS reconocido en ≤ 3 s desde la demanda de disparo y 0 errores con confianza alta), **When** se resume, **Then** cada una figura como cumplida o no cumplida con su definición exacta, su numerador y su denominador.
7. **Given** las corridas de prueba con demanda de disparo, **When** se contrastan las alertas térmicas del asistente con las que saldrían con los DNBR y PCT reales del simulador y los mismos límites, **Then** se informa por corrida cuántas alertas fueron aciertos, falsas alarmas y omisiones, y que no hubo alertas en NORM ni antes de la demanda.

---

### User Story 4 - Documentar resultados y limitaciones en el README y el entregable (Priority: P2)

El responsable deja documentado, en el README del repositorio y en el documento de entregable de la iteración, qué hace el asistente integrado, cómo ejecutarlo, qué resultados dio sobre el conjunto de prueba y cuáles son sus limitaciones, de modo que cualquier persona del equipo o el docente pueda reproducir y entender el resultado sin preguntar.

**Why this priority**: Sin documentación el resultado no se puede reproducir ni defender, pero depende de que la evaluación (historias 1 a 3) exista primero.

**Independent Test**: Leyendo solo el README y el entregable, una persona ejecuta el comando documentado y obtiene los archivos descritos; las cifras citadas coinciden con las del reporte generado.

**Acceptance Scenarios**:

1. **Given** la evaluación ya ejecutada con los datos reales, **When** se revisa el README, **Then** incluye una sección con el comando, las salidas, los resultados principales y las limitaciones.
2. **Given** el entregable de la iteración, **When** se revisa, **Then** describe lo que se hizo, los resultados con sus definiciones, las limitaciones y las métricas de la iteración (sesiones, puntos de tarea, líneas, tiempos), diciendo qué datos no se registraron.
3. **Given** un resultado desfavorable (por ejemplo, un diagnóstico que no se confirma a tiempo o una Etapa 2 que no discrimina), **When** se documenta, **Then** se describe con claridad y sin atribuirle una causa que no se ha verificado.
4. **Given** las cifras del README y del entregable, **When** se contrastan con el reporte generado, **Then** coinciden.

---

### User Story 5 - Ejecución reproducible, sin fuga y que falla de forma segura (Priority: P2)

El analista ejecuta la evaluación dos veces con la misma semilla y obtiene los mismos archivos (salvo los tiempos). Si falta algún modelo o resultado necesario, o si una corrida de prueba aparece en entrenamiento o validación, la ejecución se detiene con un mensaje claro y no publica archivos parciales.

**Why this priority**: Garantiza que lo documentado se puede regenerar y que las cifras no están contaminadas, pero no cambia lo que dice el asistente.

**Independent Test**: Ejecutar dos veces y comparar los archivos; luego quitar un modelo, o forzar una corrida de prueba dentro de entrenamiento, y comprobar que termina con error y sin salidas nuevas.

**Acceptance Scenarios**:

1. **Given** la misma semilla y los mismos datos, **When** se ejecuta dos veces, **Then** todos los archivos publicados son idénticos salvo los de tiempos.
2. **Given** una corrida de prueba presente en entrenamiento o validación en los modelos guardados, **When** se ejecuta, **Then** termina con un error de fuga de datos y no publica nada.
3. **Given** que falta un modelo guardado o el resultado de la regla de ATWS, **When** se ejecuta, **Then** termina con un mensaje en español que dice qué falta y cómo obtenerlo, y no publica nada.
4. **Given** una recomendación en el instante `t`, **When** se calcula, **Then** usa solo datos hasta `t` (se comprueba que no cambia al alterar los datos posteriores).

---

### Edge Cases

- Un instante explicado cae fuera de las 300 filas de la corrida: ese instante se omite y se informa cuántos se omitieron.
- Una corrida de prueba sin demanda de disparo (por ejemplo NORM): no hay alertas térmicas y la regla de ATWS no recomienda nada; el registro lo dice.
- Los segundos iniciales, con menos filas de las que necesita el diagnóstico: el registro dice que aún no hay diagnóstico y no se inventa uno; esos segundos no cuentan en los indicadores de diagnóstico y se informan aparte.
- Diagnóstico de la Etapa 1 que cambia entre segundos de la misma corrida (por ejemplo INCIERTO a LOCA): cada segundo se evalúa por separado y el resumen no promedia ni oculta el cambio.
- La Etapa 2 decide una rama distinta de la real en una corrida LOCA o LOCAC: se cuenta como error en el resumen y se reporta, no se corrige.
- La alerta térmica depende de límites propuestos y aún no validados con la experta: el reporte lo declara junto a las alertas.
- La estimación térmica no es fiable en régimen ATWS: el registro lo advierte cuando el procedimiento recomendado es el de ATWS.
- SHAP no instalado: todo el asistente funciona con el respaldo por oclusión, y el reporte declara que no hubo contraste entre métodos.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: El sistema MUST ejecutar el asistente de la Fase 4 sobre todas las corridas del conjunto de prueba (el definido por el reparto sin fuga del proyecto), sin omitir ninguna.
- **FR-002**: Por cada corrida de prueba y cada segundo de su serie (la línea de tiempo), el sistema MUST producir un registro con: la familia diagnosticada por la Etapa 1 y su confianza; la rama diagnosticada por la Etapa 2 o «no aplica»; la decisión de la regla de ATWS emitida hasta ese segundo; el procedimiento de emergencia recomendado; y las alertas térmicas acumuladas desde la demanda de disparo hasta ese segundo.
- **FR-003**: En los instantes explicados (10 s y 30 s después del inicio del evento en las corridas de evento y t = 60 s en NORM), el registro MUST incluir además la explicación del diagnóstico (sensores que lo justifican con su aporte y su frase en unidades físicas), el método con el que se calculó y, si fue el respaldo, el motivo. En los demás segundos MUST indicar que la explicación no se calculó.
- **FR-004**: Cada registro MUST identificar la corrida, su clase real, el segundo evaluado y su posición respecto del inicio del evento, para poder comparar lo recomendado con lo ocurrido.
- **FR-005**: El procedimiento recomendado MUST salir de la tabla fija de diagnóstico a procedimiento del proyecto y de la decisión de la regla de ATWS; ninguna otra parte del asistente puede modificar la decisión de ATWS ni inventar un procedimiento.
- **FR-006**: La decisión de ATWS usada en el segundo t MUST ser la que la regla ya había emitido con datos hasta t; antes de ese segundo el asistente MUST NOT recomendar el procedimiento de ATWS.
- **FR-007**: Si la Etapa 1 se abstiene, el registro MUST NOT recomendar procedimiento y MUST marcar revisión humana; si la Etapa 2 se abstiene, el registro MUST declararlo sin confirmar ninguna rama.
- **FR-008**: Las alertas térmicas MUST considerar solo los segundos desde la demanda de disparo, y en un registro MUST incluir únicamente las alertas ocurridas hasta el segundo evaluado.
- **FR-009**: El sistema MUST contrastar las alertas térmicas del asistente con las que saldrían usando los DNBR y PCT reales del simulador y los mismos límites, e informar por corrida los aciertos, las falsas alarmas y las omisiones, y comprobar que no hay alertas en NORM ni antes de la demanda.
- **FR-010**: El sistema MUST producir un resumen de resultados que compare lo recomendado con la clase real, por familia real y para el conjunto, con cada indicador definido con exactitud (qué se mide, sobre qué corridas y segundos, con qué denominador).
- **FR-011**: El resumen MUST informar, como mínimo: segundos con diagnóstico firme correcto, con abstención y con error de confianza alta (que suman el total de segundos con diagnóstico); ATWS reconocidos y falsas alarmas de la regla; coincidencia del procedimiento recomendado con el esperado para la clase real; número de corridas con alertas térmicas y su contraste con las curvas reales; y cuántas explicaciones se calcularon con SHAP y cuántas con el respaldo.
- **FR-012**: El resumen MUST declarar como cumplida o no cumplida cada una de las metas heredadas de 008 y 009, medidas sobre la recomendación integrada y con su definición exacta: diagnóstico firme y correcto en ≤ 10 s desde la falla, ATWS reconocido en ≤ 3 s desde la demanda de disparo, y 0 errores con confianza alta.
- **FR-013**: Los resultados desfavorables y las metas no cumplidas MUST publicarse con el mismo detalle que los favorables y marcarse explícitamente como no cumplidos.
- **FR-014**: El sistema MUST guardar la línea de tiempo de recomendaciones, las explicaciones y el resumen en archivos legibles por una persona y por otras herramientas, junto con un reporte de texto con el resumen, las limitaciones y el aviso consultivo.
- **FR-015**: Todos los archivos MUST publicarse de forma atómica: o se publican todos o ninguno.
- **FR-016**: El sistema MUST verificar, antes de calcular, que ninguna corrida de prueba figura en entrenamiento ni en validación de los modelos guardados ni de la regla de ATWS, y MUST detenerse con error de fuga de datos si la hay.
- **FR-017**: Cada recomendación en el segundo `t` MUST usar únicamente datos hasta `t`; el reemplazo de sensores y las referencias MUST salir solo de las corridas de entrenamiento.
- **FR-018**: El sistema MUST ser reproducible: con la misma semilla y los mismos datos, todos los archivos son idénticos salvo los que registran tiempos, que se publican aparte.
- **FR-019**: Si falta algún componente necesario (modelo de Etapa 1, de Etapa 2, estimador térmico o regla de ATWS), el sistema MUST terminar con un mensaje en español que indique qué falta y cómo obtenerlo, sin publicar archivos parciales. La falta de SHAP no es un error: se usa el respaldo por oclusión.
- **FR-020**: Toda salida (registro, resumen, reporte, README y entregable) MUST declarar que es consultiva, que el operador decide, que los sensores explican la decisión del modelo y no la causa física del evento, y que no sustituye la regla de ATWS ni la lógica de protección.
- **FR-021**: El reporte MUST declarar las limitaciones aplicables: número de corridas de prueba, límites térmicos propuestos y no validados, estimación térmica poco fiable en ATWS, sensores redundantes, explicación no causal, y la no firmeza de los diagnósticos cuando existan.
- **FR-022**: El README MUST incluir una sección de la funcionalidad con el comando, las salidas, los resultados principales y las limitaciones, y el entregable de la iteración MUST describir lo hecho, los resultados, las limitaciones y las métricas de la iteración, indicando qué datos no se registraron.
- **FR-023**: Las cifras citadas en el README y en el entregable MUST coincidir con las del reporte generado por la ejecución con los datos reales.

### Key Entities *(include if feature involves data)*

- **Corrida de prueba**: simulación completa de PWR 3L asignada al conjunto de prueba por el reparto sin fuga; tiene una clase real (NORM, LOCA, LOCAC, TRIP_OK, ATWS), un instante de inicio del evento y, si lo hay, un instante de demanda de disparo.
- **Segundo evaluado**: cada segundo de una corrida de prueba para el que se arma la recomendación; solo usa datos hasta ese segundo. El conjunto de todos los segundos de una corrida es su línea de tiempo.
- **Instante explicado**: segundo evaluado en el que además se calcula la explicación; son los fijos de 015 (10 s y 30 s después del inicio del evento y t = 60 s en NORM).
- **Recomendación integrada**: registro de un segundo evaluado con la familia y confianza de la Etapa 1, la rama de la Etapa 2 (o «no aplica»), la decisión de ATWS, el procedimiento recomendado, la marca de revisión humana y las alertas térmicas acumuladas.
- **Explicación asociada**: sensores que justifican el diagnóstico del registro de un instante explicado, con aporte y frase en unidades físicas, método (SHAP u oclusión), motivo si fue el respaldo y si el diagnóstico es firme.
- **Procedimiento esperado**: procedimiento que le correspondería a la clase real de la corrida según la tabla fija, usado solo para medir la coincidencia, nunca para recomendar.
- **Resumen de resultados**: indicadores por familia real y globales, con definición, numerador, denominador y marca de cumplido o no cumplido para las metas heredadas de 008 y 009.
- **Contraste de alertas**: comparación, por corrida, de las alertas térmicas del asistente con las que saldrían con los DNBR y PCT reales del simulador (aciertos, falsas alarmas y omisiones).
- **Limitación documentada**: condición que acota lo que se puede concluir de los resultados, con su alcance y, cuando se conoce, su causa verificada.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: El 100 % de las corridas de prueba tiene un registro por cada segundo de su serie (corridas × segundos), y el 100 % de los instantes explicados esperados tiene su explicación (descontando los fuera de rango, que se informan).
- **SC-002**: El 100 % de los registros incluye todos los componentes (diagnóstico, rama o «no aplica», decisión de ATWS, procedimiento y alertas) y, en los instantes explicados, la explicación; cuando un componente no aplica figura el motivo explícito, y ninguno queda en blanco sin explicación.
- **SC-003**: En dos ejecuciones con la misma semilla, el 100 % de los archivos publicados son idénticos salvo los de tiempos.
- **SC-004**: El 100 % de los intentos con una corrida de prueba presente en entrenamiento o validación se rechaza con un error de fuga y sin publicar nada; el 100 % de las ejecuciones con un componente faltante termina con mensaje claro y sin publicar nada.
- **SC-005**: Para al menos una corrida de cada clase de prueba, un revisor comprueba a mano que los conteos del resumen coinciden con los registros guardados, y que los valores de sensores citados en las explicaciones coinciden con los datos de la corrida.
- **SC-006**: El reporte presenta cada indicador con su definición, numerador y denominador, y los tres indicadores de diagnóstico (correcto, abstención, error de confianza alta) suman exactamente el total de segundos con diagnóstico de cada familia.
- **SC-007**: Cada meta no cumplida o resultado desfavorable aparece en el reporte, en el README y en el entregable con el mismo nivel de detalle que los favorables; ninguno se omite.
- **SC-008**: La evaluación completa con los datos reales termina en menos de 10 minutos en un equipo de escritorio sin tarjeta gráfica.
- **SC-009**: El 100 % de las cifras del README y del entregable coincide con las del reporte generado.
- **SC-010**: Cada una de las tres metas heredadas de 008 y 009 figura como cumplida o no cumplida con su definición, numerador y denominador, y para cada corrida con demanda de disparo el reporte informa aciertos, falsas alarmas y omisiones de las alertas térmicas frente a las curvas reales.

## Assumptions

- El conjunto de prueba es el definido por el reparto sin fuga del proyecto (13 corridas con los datos actuales: 3 NORM, 5 LOCA/LOCAC, 5 transitorios con disparo, TRIP_OK y ATWS) y no se vuelve a repartir.
- El asistente integra piezas que ya existen y no las modifica: clasificador de Etapa 1 (005), clasificador de Etapa 2 (009), regla de ATWS (006), estimador térmico (012), mapeo de procedimientos y alertas (014) y explicabilidad (015). Esta funcionalidad las orquesta, mide y documenta.
- La explicabilidad (015) está disponible en la rama de trabajo; la evaluación integrada se apoya en ella y por eso esta rama parte de la de 015.
- La línea de tiempo cubre cada segundo de las 300 filas de cada corrida de prueba; los instantes explicados son los de 015 (10 s y 30 s después del inicio del evento y t = 60 s en NORM), definidos en la aclaración.
- Los DNBR y PCT reales del simulador forman parte de los datos de PWR 3L (son los objetivos del estimador térmico de 012) y se usan solo para contrastar las alertas, nunca para recomendar.
- Las definiciones exactas de las metas de 008 y 009 se heredan tal como están documentadas en esas funcionalidades; esta funcionalidad no las cambia.
- El procedimiento esperado para cada clase real sale de la misma tabla fija de 014 (LOCA y LOCAC: E-1 y ES-1.2; ATWS: FR-S.1; transitorios sin ATWS: E-0; NORM: ninguno); no es una validación de la experta.
- Los límites térmicos de alerta (DNBR y PCT) son los propuestos en 014 y siguen pendientes de validación con la experta; el reporte lo declara.
- Los modelos guardados (Etapa 1, Etapa 2, estimador térmico) y el resultado de la regla de ATWS se generan con sus comandos existentes; si no están, la evaluación no los entrena por su cuenta y avisa cómo obtenerlos.
- SHAP es opcional: si no está disponible se usa el respaldo por oclusión.
- Esta funcionalidad es solo de evaluación y documentación consultiva: no actúa sobre la planta, no es una interfaz de operador y no amplía el alcance de LOCA y ATWS de la constitución.
- Las métricas de la iteración (sesiones, puntos de tarea, líneas) se registran con la extensión de métricas; los tokens, el costo y los factores COCOMO no se registran con certeza y se informan como no registrados.
