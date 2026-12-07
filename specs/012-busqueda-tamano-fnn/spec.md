# Feature Specification: Búsqueda del tamaño de la red FNN-SELU con validación cruzada (PWR 3L)

**Feature Branch**: `012-busqueda-tamano-fnn`

**Created**: 2026-12-05

**Status**: Draft

**Input**: User description: "Búsqueda del tamaño de la red FNN-SELU con validación cruzada (responsable Abner Arboleda) en PWR 3L. La FNN-SELU estima en cada segundo el margen térmico (DNBR y PCT) a partir de las variables medibles de la planta. Probar anchos {32, 64, 128, 256} y profundidades {3, 5, 6} capas ocultas, con la red de 10 neuronas de Qi Lu et al. como referencia. Validación cruzada agrupada sin fuga sobre las corridas de entrenamiento y validación del reparto de 004; la prueba solo se usa una vez, con la configuración elegida. Elegir por el error en la región de plena potencia (donde el DNBR está cerca de su límite), no solo por el error global. Reportar por configuración y por partición, de forma reproducible y consultiva."

## Clarifications

### Session 2026-12-05

- Q: ¿Cómo se define la región de plena potencia en la que se elige el tamaño? → A: Segundos con potencia (PWNT) ≥ 98 % de la inicial de la corrida (FR-006).
- Q: ¿Qué forma tiene la red de referencia de 10 neuronas de Qi Lu et al.? → A: 6 capas ocultas de 10 neuronas, la profundidad de Qi Lu et al. (FR-005a).
- Q: ¿Qué error en la región de plena potencia decide la elección? → A: El promedio del MAE de DNBR y del MAE de PCT, cada uno normalizado por la desviación de su objetivo en la región (FR-008).
- Q: ¿Cómo se desempata cuando varias configuraciones tienen un error parecido? → A: Regla de un error estándar; entre las empatadas, menor error global y luego menos parámetros (FR-008).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Comparar los tamaños de red con validación cruzada sin fuga (Priority: P1)

Un analista entrena y evalúa la red FNN-SELU que estima el margen térmico (DNBR y temperatura pico de la vaina, PCT) en cada uno de los 12 tamaños pedidos (anchos 32, 64, 128 y 256 neuronas por capa; profundidades de 3, 5 y 6 capas ocultas) y en la red de referencia de 10 neuronas de Qi Lu et al. Usa validación cruzada agrupada: las corridas de entrenamiento y validación del reparto de 004 se reparten en particiones por grupos completos, cada configuración se entrena con las mismas particiones y se evalúa en la partición que no vio. Para cada configuración y partición obtiene el error en la región de plena potencia y el error global.

**Why this priority**: Es la tarea. Sin una comparación sin fuga y con las mismas particiones para todas las configuraciones, la elección del tamaño no se puede defender.

**Independent Test**: Ejecutar la búsqueda con datos sintéticos pequeños y comprobar que hay un resultado por configuración y partición, que ninguna corrida ni grupo aparece en entrenamiento y evaluación de la misma partición, y que el error se informa en la región de plena potencia y en global.

**Acceptance Scenarios**:

1. **Given** las corridas de entrenamiento y validación del reparto de 004, **When** se forman las particiones de la validación cruzada, **Then** cada grupo de corridas (el de 004: misma rotura o pareja de transitorios gemelos) queda entero en una sola partición, y todas las configuraciones usan las mismas particiones.
2. **Given** una partición, **When** se entrena una configuración, **Then** el escalado de entradas y salidas se ajusta solo con las corridas de entrenamiento de esa partición y la evaluación usa solo la partición excluida.
3. **Given** cada segundo de una corrida, **When** la red estima el margen, **Then** usa solo las variables medibles de la planta recibidas hasta ese segundo (nunca DNBR, PCT u otras variables de margen como entradas).
4. **Given** las 13 configuraciones (12 de la cuadrícula y la referencia), **When** termina la búsqueda, **Then** cada una tiene, por partición y en promedio con su dispersión, el error de DNBR y de PCT en la región de plena potencia y en global, su número de parámetros y su tiempo de entrenamiento.

---

### User Story 2 - Elegir el tamaño por el error en plena potencia y compararlo con la referencia (Priority: P1)

El analista obtiene la configuración elegida según el error en la región de plena potencia (donde el DNBR está cerca de su límite de seguridad), no según el error global, que domina el tramo posterior al disparo. Ve también qué configuración se habría elegido por el error global, cuánto mejora (o no) cada configuración frente a la red de 10 neuronas de Qi Lu et al., y el resultado de una única evaluación en las corridas de prueba de la configuración elegida y de la referencia.

**Why this priority**: Es el criterio que pide la tarea. Elegir por el error global favorecería a la red que mejor sigue el DNBR después del disparo, cuando ya no hay riesgo de crisis de ebullición.

**Independent Test**: Con resultados de validación cruzada conocidos, comprobar que la regla de elección devuelve la configuración esperada, que se informa también la elegida por error global, y que la prueba se evalúa una sola vez con la elegida y la referencia.

**Acceptance Scenarios**:

1. **Given** los errores de validación cruzada de las 12 configuraciones, **When** se aplica la regla de elección (FR-008), **Then** se elige una configuración según el error en plena potencia, con la regla de desempate explicada en el reporte.
2. **Given** la configuración elegida, **When** se genera el reporte, **Then** aparece también la configuración de menor error global y si ambas coinciden.
3. **Given** la red de referencia de 10 neuronas, **When** se compara con cada configuración, **Then** se informa la diferencia de error en plena potencia y en global, y si la mejora supera la dispersión entre particiones; si la referencia es igual o mejor, se dice así.
4. **Given** la configuración elegida y la referencia, **When** termina la validación cruzada, **Then** ambas se reentrenan con todas las corridas de entrenamiento y validación y se evalúan una sola vez en las corridas de prueba; ese resultado no cambia la elección.

---

### User Story 3 - Reporte reproducible para el informe del proyecto (Priority: P2)

El analista obtiene con un solo comando un reporte legible y tablas con todos los resultados por configuración y por partición, para incluirlos en el informe del proyecto y para que la siguiente etapa (la red de margen del sistema consultivo) use el tamaño elegido.

**Why this priority**: Deja la elección documentada y repetible; la tarea se cumple con las historias 1 y 2.

**Independent Test**: Ejecutar dos veces con la misma semilla y comprobar que las tablas son idénticas, que toda salida lleva el aviso consultivo y que, si falla algo, no queda una salida a medias.

**Acceptance Scenarios**:

1. **Given** una ejecución terminada, **When** se revisan las salidas, **Then** hay una tabla con una fila por configuración y partición, una tabla resumen por configuración, el resultado de prueba y un reporte de texto con la elección y su justificación.
2. **Given** dos ejecuciones con los mismos datos y la misma semilla, **When** se comparan sus tablas de error, **Then** son idénticas.
3. **Given** cualquier salida, **When** se abre, **Then** lleva el aviso de que es un resultado consultivo de análisis y no una herramienta de operación.

---

### Edge Cases

- El DNBR crece sin límite después del disparo (miles en ATWS): para que el error global no lo dominen esos valores sin interés de seguridad, el objetivo de DNBR se acota a un máximo (FR-003) y se informa.
- Una corrida de operación normal está toda a plena potencia: todas sus filas cuentan en la región de plena potencia.
- Una partición sin filas de plena potencia en su parte de evaluación (no ocurre con estos datos, porque toda corrida empieza a plena potencia): su error de la región queda «sin datos» y no se promedia.
- Un entrenamiento diverge (valores no numéricos): la configuración se informa como fallida en esa partición y no puede ser elegida.
- Dos configuraciones con el mismo error en plena potencia: se desempata según FR-008.
- El reparto de 004 no se puede reproducir o no pasa su verificación (fuga): la búsqueda se detiene con un error, sin publicar nada.
- Faltan los datos de origen o la biblioteca de aprendizaje: se detiene con un mensaje claro y sin salida a medias.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: El sistema MUST usar solo las corridas usables de PWR 3L y el reparto sin fuga de 004 con la semilla 42, verificado antes de entrenar; MUST detenerse con un error si la verificación falla.
- **FR-002**: El sistema MUST formar k = 5 particiones de validación cruzada con las corridas de entrenamiento y validación del reparto de 004, con cada grupo de 004 entero en una sola partición, de forma reproducible con la semilla; las mismas particiones MUST usarse para todas las configuraciones. Las corridas de prueba MUST NOT usarse en la validación cruzada.
- **FR-003**: El sistema MUST estimar en cada segundo de cada corrida dos objetivos: el DNBR, acotado al intervalo [1, 5], y la PCT en °C. Las entradas MUST ser causales y solo de variables medibles de la planta (las 26 de la preparación de 002): el valor en el segundo t relativo al inicial de la corrida y estadísticas acumuladas de [0, t] (media, máximo, mínimo y desviación). Las variables de margen MUST NOT usarse como entradas.
- **FR-004**: El escalado de entradas y objetivos MUST ajustarse solo con las corridas de entrenamiento de cada partición (o de entrenamiento y validación en el entrenamiento final de FR-010).
- **FR-005**: El sistema MUST evaluar la cuadrícula de 12 configuraciones FNN-SELU: anchos {32, 64, 128, 256} neuronas por capa oculta × profundidades {3, 5, 6} capas ocultas, todas las capas ocultas del mismo ancho con activación SELU y la inicialización que SELU requiere; y MUST evaluar como referencia la red de 10 neuronas de Qi Lu et al. (FR-005a). Todas MUST entrenarse con el mismo procedimiento (épocas, tasa de aprendizaje, tamaño de lote, función de pérdida y semilla).
- **FR-005a**: La red de referencia MUST ser una FNN-SELU de 10 neuronas por capa oculta con la profundidad de Qi Lu et al. (6 capas ocultas), entrenada igual que las demás.
- **FR-006**: La región de plena potencia MUST definirse como los segundos en que la potencia de la planta (variable medible PWNT) es al menos el 98 % de su valor inicial en la corrida. El reporte MUST indicar cuántas filas caen en la región por partición.
- **FR-007**: Para cada configuración y partición, el sistema MUST calcular, en la región de plena potencia y en global: error absoluto medio (MAE) y raíz del error cuadrático medio (RMSE) del DNBR y de la PCT, y el coeficiente de determinación (R²); y MUST informar el número de parámetros y el tiempo de entrenamiento. Por configuración MUST informar la media y la desviación estándar entre particiones.
- **FR-008**: La configuración elegida MUST ser la de menor error combinado en la región de plena potencia: la media entre particiones del promedio del MAE de DNBR y del MAE de PCT, cada uno dividido entre la desviación estándar de su objetivo en la región de plena potencia de las corridas de entrenamiento de la partición. El error combinado global se calcula igual sobre todas las filas, dividiendo entre la desviación estándar global de cada objetivo en las corridas de entrenamiento de la partición. Para no elegir por diferencias dentro del ruido, MUST aplicarse la regla de un error estándar: entre las configuraciones cuyo error combinado no supera el mejor más su error estándar entre particiones, se elige la de menor error combinado global y, si persiste el empate, la de menos parámetros. La referencia MUST NOT poder ser elegida (es la línea de comparación).
- **FR-009**: El sistema MUST informar la configuración que se elegiría solo por el error combinado global, si coincide con la elegida, y para cada configuración la diferencia frente a la referencia en plena potencia y en global, indicando si la mejora supera un error estándar. Si la referencia es igual o mejor que la elegida, MUST decirlo.
- **FR-010**: Tras la validación cruzada, el sistema MUST entrenar la configuración elegida y la referencia con todas las corridas de entrenamiento y validación y evaluarlas una sola vez en las corridas de prueba, con las mismas métricas de FR-007. El resultado de prueba MUST NOT influir en la elección.
- **FR-011**: El sistema MUST producir: una tabla con una fila por configuración y partición, una tabla resumen por configuración, el resultado de prueba, un archivo de datos con todo lo anterior y la definición exacta de cada métrica y de la región, y un reporte de texto con la elección y su justificación. Toda salida MUST llevar el aviso consultivo.
- **FR-012**: El sistema MUST generar todo con un solo comando documentado, reproducible con la misma semilla, y publicar sus salidas todas juntas o ninguna.
- **FR-013**: El sistema MUST NOT modificar los datos de origen ni usar datos de otra planta (NPPAD).

### Key Entities

- **Configuración**: ancho por capa oculta, número de capas ocultas, número de parámetros; es de la cuadrícula o la referencia.
- **Partición de validación cruzada**: conjunto de grupos de corridas que se excluye para evaluar; las demás corridas de entrenamiento y validación se usan para entrenar.
- **Región de plena potencia**: segundos de cada corrida con potencia ≥ 98 % de la inicial.
- **Resultado por partición**: errores de DNBR y PCT (MAE, RMSE, R²) en plena potencia y en global, filas de cada región, tiempo de entrenamiento y estado (completado o fallido).
- **Resumen por configuración**: media y desviación de cada error entre particiones, error combinado en plena potencia y global, error estándar y diferencia frente a la referencia.
- **Elección**: configuración elegida, regla aplicada, configuración que elegiría el error global y resultado único en prueba de la elegida y de la referencia.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Las 13 configuraciones tienen resultado en las 5 particiones (65 evaluaciones), o su fallo informado.
- **SC-002**: 0 corridas y 0 grupos aparecen a la vez en entrenamiento y evaluación de una misma partición, y 0 corridas de prueba se usan antes de la evaluación final.
- **SC-003**: El reporte nombra una única configuración elegida, con la regla aplicada y los números que la justifican, y la compara con la elegida por error global y con la referencia.
- **SC-004**: Dos ejecuciones con los mismos datos y la misma semilla producen tablas de error idénticas.
- **SC-005**: La búsqueda completa termina en menos de 30 minutos en una computadora portátil sin aceleración gráfica.
- **SC-006**: Las corridas de prueba se evalúan exactamente una vez por modelo final (elegido y referencia), después de la elección.

## Assumptions

- El procedimiento de entrenamiento y las entradas siguen el estimador térmico de referencia del proyecto IANuclear para PWR 3L: 26 variables medibles relativas a su valor inicial más 4 estadísticas causales acumuladas (130 entradas), objetivos estandarizados, error cuadrático medio como pérdida, sin abandono (dropout), 20 épocas, tasa de aprendizaje 3·10⁻⁴ y lotes de 256 filas. Con ese estimador, la red de 6 capas ocultas (256-256-128-128-64-64) alcanzó R² de 0,983 (DNBR) y 0,992 (PCT) en validación cruzada; esta funcionalidad no depende de esas cifras.
- Datos medidos (PWR 3L, 91 corridas usables): a plena potencia el DNBR inicial es 2,3 y la PCT inicial 549 °C; después del disparo el DNBR llega a miles. Las filas con potencia ≥ 98 % de la inicial son el 24 % del total, con DNBR entre 1,74 y 2,41 y PCT entre 542 y 606 °C. Por eso el error global, aun con el DNBR acotado a 5, lo domina el tramo posterior al disparo.
- Qi Lu et al. (2021) usan una FNN-SELU de 6 capas ocultas; la tarea fija la referencia en 10 neuronas por capa.
- El reparto es el de 004 (63 corridas de entrenamiento, 15 de validación y 13 de prueba); la validación cruzada usa las 78 de entrenamiento y validación, así que cada partición evalúa unas 15 corridas.
- Con 13 corridas de prueba la cifra final tiene mucha incertidumbre; se informa tal como sale.
- Integrar la red elegida en el sistema consultivo queda fuera de esta funcionalidad.
