# Investigación: Evaluación integrada de la Fase 4 (016)

Sin marcadores `NEEDS CLARIFICATION`. Cada decisión se tomó leyendo el código existente de 005, 006, 008, 009, 012, 014 y 015.

## 1. Orquestar sin reentrenar ni modificar

- **Decisión**: el paquete nuevo solo importa de los existentes. Usa los modelos guardados (`modelos/etapa1`, `modelos/etapa2`, `modelos/estimador_termico`) y no entrena nada.
- **Motivo**: la evaluación mide el sistema tal como está; reentrenar cambiaría lo medido y abriría vías de fuga.
- **Alternativas**: entrenar los modelos que falten dentro del comando (descartado: oculta cuál es el modelo evaluado y alarga la ejecución); copiar código de 008 o 014 (descartado: duplica lógica y puede divergir).
- **Consecuencia**: `modelos/estimador_termico` no existe en el repositorio de trabajo y hay que entrenarlo con `entrenar-estimador-termico` antes de ejecutar (≈ 10 s). El comando lo dice si falta.

## 2. Línea de tiempo segundo a segundo

- **Decisión**: la Etapa 1 se reproduce con `tiempo_deteccion.reproduccion.reproducir`, que da, para τ = 5…299, las probabilidades con solo los datos hasta τ (la ventana de 30 s de 005) y la familia confirmada. Los segundos 0 a 4 no tienen diagnóstico y se marcan `SIN_DIAGNOSTICO`.
- **Motivo**: es exactamente lo que ya mide 008; los resultados de la meta de diagnóstico deben coincidir con los de 008 y eso sirve de comprobación cruzada.
- **Estimador térmico**: `estimar(serie)` se llama una vez por corrida; sus características son causales (acumulados sobre `[0..t]`), así que el valor en `t` no depende de filas posteriores. Una prueba lo comprueba alterando filas posteriores.
- **Etapa 2**: se llama a `clasificar(serie[:t+1], familia)` en cada segundo con la serie cruda `[PWR, PWNT]` (300 × 2); solo aplica si la familia del asistente es LOCA, si no devuelve `NO_APLICA` sin ejecutar el modelo.

## 3. Qué es «el diagnóstico del asistente» en un segundo

- **Decisión**: la familia con probabilidad ≥ 0,80 en ese segundo; si ninguna llega, `INCIERTO`. Es lo que ven el mapeo de 014 y la explicación de 015.
- **Para las metas** se usa, además, la familia **confirmada** de 005 y 008 (≥ 0,80 en τ − 1 y τ), calculada con las mismas probabilidades.
- **Motivo**: así las explicaciones (que explican la clase con p ≥ 0,80 de ese instante) y las recomendaciones coinciden segundo a segundo, y las metas se miden con su definición original. El reporte lo declara para que no se confundan.
- **Alternativa descartada**: usar siempre la confirmada; haría que la explicación y la recomendación pudieran referirse a clases distintas en el mismo segundo.

## 4. Decisión de ATWS causal

- **Decisión**: con la regla de 006 calibrada solo con entrenamiento, el estado en el segundo `t` es:
  - `sin demanda`: aún no hay señal de demanda de disparo (`t < t_señal`), o la corrida nunca la tiene.
  - `en espera`: ya hay señal pero todavía no se llega al segundo de decisión (`t_señal ≤ t < t_decisión`).
  - `posible ATWS` o `sin ATWS`: desde `t_decisión` (= demanda + 2 s hacia arriba), según el flujo neutrónico en ese segundo.
- **Motivo**: 014 usaba la decisión final de toda la corrida, que usa información posterior a `t` (aclaración de la sesión 2026-12-14). Con esto, antes de `t_decisión` no se recomienda FR-S.1.
- **Conflicto registrado**: si la regla dice `posible ATWS` pero la Etapa 1 no diagnostica TRANS, la tabla de 014 no da FR-S.1 (solo tiene `(TRANS, True)`). Se mantiene la tabla fija (FR-005) y se cuenta como **conflicto regla–Etapa 1** en el resumen y en la línea de tiempo, sin ocultarlo.

## 5. La regla de ATWS se calibra dentro del comando

- **Decisión**: se usa `regla_atws.cli.construir_casos` y `regla_atws.regla.calibrar` con los casos de entrenamiento, igual que 008. No se lee `resultados_regla_atws/evaluacion.csv`.
- **Motivo**: leer un CSV intermedio no permite saber con qué reparto se generó ni da la decisión segundo a segundo. Calibrar en el comando garantiza que solo se usa entrenamiento.
- **Consecuencia**: la supuesta falta de un «resultado de la regla» deja de ser un modo de fallo; los fallos posibles son datos o modelos.

## 6. Verificación de fuga

- **Decisión**: se reconstruye el reparto con `repartir(formar_grupos(corridas), semilla)` y `verificar_reparto`. Para cada modelo guardado se comprueba:
  - Etapa 1 y estimador térmico: las listas `corridas` coinciden, conjunto por conjunto, con el reparto (como hace 008).
  - Etapa 2: solo lista ramas LOCA/LOCAC; sus ids existen y no hay ninguna corrida de prueba del reparto en sus listas de entrenamiento o validación, ni ninguna de sus corridas de prueba en entrenamiento o validación de la Etapa 1.
- **Error**: `ErrorFuga` (con el mensaje «FUGA DE DATOS» de 004) o `ErrorModelo` pidiendo regenerar el modelo; en ambos casos no se publica nada.

## 7. Dos referencias de tiempo (hay que decirlo)

- **Instante de la falla** (`tiempo_deteccion.falla.instante_falla`): lo usan las metas de 008 y la partición «antes / desde la falla» de los indicadores.
- **Inicio del evento** (`clasificador_etapa1.eventos.inicios_evento`): lo usan los instantes explicados de 015 (+10 s y +30 s).
- **Decisión**: se mantienen las dos porque cada una viene de su funcionalidad y así las cifras son comparables con 008 y 015; el reporte nombra cuál usa cada indicador. En las corridas inciertas (sin falla fiable) los segundos se informan aparte y no entran en los indicadores antes/después.

## 8. Clase real y procedimiento esperado por segundo

- **Decisión**: la familia real en el segundo `t` es `NORM` si la corrida es NORM o si `t` es anterior a la falla; en otro caso es la familia de su clase (`FAMILIA_DE_CLASE`). El procedimiento esperado sale de la misma tabla fija: `mapeo_eop.mapeo.procedimiento(familia_real, atws=(clase == "ATWS"))`, y es vacío antes de la falla.
- **Motivo**: no se duplica la tabla; antes de la falla cualquier recomendación de evento es una falsa alarma y debe contarse como tal. No es una validación de la experta.

## 9. Indicadores de diagnóstico

- **Decisión**: por grupo (familia real de la corrida × «antes de la falla» / «desde la falla»), sobre los segundos con diagnóstico (τ ≥ 5): `correcto` (la familia diagnosticada es la real), `abstencion` (`INCIERTO`) y `error_confianza_alta` (otra familia con p ≥ 0,80). Suman exactamente el total del grupo.
- **Procedimiento**: por segundo, `coincide` (igual al esperado), `ninguno` (se recomienda vacío cuando se esperaba algo, o `INCIERTO`) y `distinto`. Si se esperaba vacío y se recomienda algo, es `distinto` (falsa alarma).

## 10. Alertas térmicas y contraste con las curvas reales

- **Decisión**: se usa `mapeo_eop.mapeo.alertas_termicas` con la estimación y con las columnas `DNBR` y `TPCT` reales de la corrida, con el mismo `t_demanda` y los mismos límites (DNBR < 1,30 y PCT > 1204 °C, propuestos y no validados).
- **Contraste**: por corrida y tipo de alerta (DNBR, PCT) y segundo desde la demanda: `acierto` (alerta estimada y real), `falsa_alarma` (solo estimada) y `omision` (solo real). Además, `alertas_antes_de_demanda` y `alertas_en_norm` se comprueban en 0.
- **Salvedad**: el estimador no es fiable en ATWS (012); el reporte lo advierte y el resultado se publica igual.

## 11. Explicaciones en instantes fijos

- **Decisión**: los instantes salen de `explicabilidad.evaluacion.instantes_prueba` (+10 s, +30 s del inicio del evento; t = 60 s en NORM) y se explican con `explicar_etapa1` y `explicar_etapa2` en modo `auto` (SHAP con respaldo por oclusión). La Etapa 2 recibe como familia la que diagnostica el asistente en ese segundo, así que puede ser `NO_APLICA`.
- **Referencias**: `referencia_etapa1` y `referencia_etapa2` de 015. La Etapa 2 no lista corridas NORM en su `modelo.json`; se usan las de entrenamiento de la Etapa 1 (mismo reparto), como en 015.
- **Motivo**: es lo que 015 ya validó. No se vuelve a calcular el contraste SHAP–oclusión (ya está en 015); aquí solo se cuenta cuántas explicaciones salieron por cada método.

## 12. Metas heredadas

| Meta | Definición | Origen |
|---|---|---|
| `diagnostico_10s` | Corridas de evento de prueba no inciertas con la familia correcta confirmada (≥ 0,80 en τ − 1 y τ) en ≤ 10 s desde la falla; no detectada cuenta como incumplida | 008 |
| `atws_3s` | ATWS de prueba reconocidos por la regla en ≤ 3 s desde la demanda de disparo (solo prueba; 008 mide validación y prueba) | 008 |
| `errores_confianza_alta` | Corridas de prueba sin ningún segundo con otra familia con p ≥ 0,80, en los 30 s siguientes a la falla (eventos) o en toda la corrida (NORM). Subindicador: la rama de la Etapa 2 decidida con p ≥ 0,80 y equivocada en esos 30 s | 005 (SC-002) y 009 (SC-001) |

- Se reutilizan las funciones de 008 (`resultados_por_corrida`, `tiempo_diagnostico`) para que la meta de diagnóstico y la de ATWS coincidan con lo publicado en 008; una prueba lo comprueba.
- Cada meta se publica con numerador, denominador y `cumple` verdadero/falso, también si no se cumple.

## 13. Salidas

- **Decisión**: ocho archivos, publicados juntos con `preparacion_datos.salida.publicar` (atómico), con 6 decimales y orden determinista: `linea_tiempo.csv`, `explicaciones.csv`, `explicaciones.json`, `resumen.json`, `resumen_familias.csv`, `alertas.csv`, `reporte.txt` y `tiempos.csv` (el único que depende de la máquina). Detalle en [contracts/salidas.md](contracts/salidas.md).

## 14. Rendimiento

- **Medido en piezas previas**: 008 reproduce Etapa 1 y regla en ≈ 1 min; 015 explica 33 diagnósticos con SHAP en ≈ 23 s. La Etapa 2 segundo a segundo añade unas 1 250 llamadas pequeñas (5 corridas × ≈ 250 s). Se espera menos de 3 minutos; la meta es 10 (SC-008).

## 15. Limitaciones que el reporte declara

- Solo 13 corridas de prueba (3 NORM, 5 LOCA/LOCAC, 5 TRIP_OK/ATWS): las cifras son orientativas.
- Límites térmicos propuestos y sin validar con la experta; estimación térmica poco fiable en ATWS.
- Cascada real: si la Etapa 1 no confirma LOCA, la Etapa 2 no se ejecuta; con una Etapa 1 mayormente `INCIERTO` en LOCA, la Etapa 2 rara vez actúa.
- Dos referencias de tiempo (falla e inicio del evento).
- Sensores redundantes y explicación no causal (heredadas de 015).
- La tabla de procedimientos y el procedimiento esperado por clase son propuestas, no validadas.
- SHAP opcional: sin él, todas las explicaciones son por oclusión.

## 16. Documentación

- Sección del README «Evaluación integrada de la Fase 4 (funcionalidad 016)» y `ENTREGABLES-016-evaluacion-integrada-fase4.md` (formato de los entregables anteriores), con las cifras copiadas del reporte generado y las métricas de la iteración. El orden en el flujo es: ejecutar con los datos reales, leer el reporte y recién entonces escribir la documentación (FR-023).
