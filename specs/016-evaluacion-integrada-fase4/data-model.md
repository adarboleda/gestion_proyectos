# Modelo de datos: Evaluación integrada de la Fase 4 (016)

No hay base de datos: son registros en memoria que se publican como CSV y JSON.

## Registro de línea de tiempo (una fila por corrida de prueba y segundo)

| Campo | Tipo | Regla |
|---|---|---|
| `corrida` | texto | Id de la corrida (R44, R19…) |
| `clase_real` | texto | NORM, LOCA, LOCAC, TRIP_OK o ATWS |
| `familia_real` | texto | NORM, LOCA o TRANS (`FAMILIA_DE_CLASE`) |
| `segundo` | entero | 0…299 |
| `desde_inicio_s` | entero o vacío | `segundo` menos el inicio del evento (redondeado hacia arriba); vacío en NORM (FR-004) |
| `fase` | texto | `sin_falla` (NORM), `antes_falla`, `desde_falla` o `sin_referencia` (corrida incierta) |
| `familia_real_t` | texto | NORM si la corrida es NORM o `antes_falla`; la familia de su clase si `desde_falla`; vacío si `sin_referencia` |
| `p_NORM`, `p_LOCA`, `p_TRANS` | decimal | Probabilidades de la Etapa 1 con datos hasta `segundo`; vacías si `segundo < 5` |
| `diagnostico` | texto | NORM, LOCA, TRANS (p ≥ 0,80), `INCIERTO` o `SIN_DIAGNOSTICO` (`segundo < 5`) |
| `confirmada` | texto | Familia confirmada de 005 (≥ 0,80 en τ − 1 y τ) o vacío |
| `rama` | texto | `LOCA`, `LOCAC`, `UNCERTAIN` si la Etapa 2 corrió; `NO_APLICA` si el diagnóstico no es LOCA; vacío sin diagnóstico |
| `p_rama_LOCA`, `p_rama_LOCAC` | decimal | Probabilidades de la Etapa 2; vacías si no corrió |
| `decision_atws` | texto | `sin demanda`, `en espera`, `posible ATWS` o `sin ATWS` (causal, ver research §4) |
| `procedimiento` | texto | Procedimientos de la tabla fija separados por `+` o `ninguno` |
| `revision_humana` | booleano | Verdadero si el diagnóstico es `INCIERTO` |
| `conflicto_atws` | booleano | Verdadero si la regla dice `posible ATWS` y el diagnóstico no es TRANS |
| `procedimiento_esperado` | texto | Según la clase real y la fase; `ninguno` antes de la falla y en NORM |
| `resultado_procedimiento` | texto | `coincide`, `ninguno` o `distinto` (research §9) |
| `dnbr_est`, `pct_est` | decimal | Estimación térmica (causal) |
| `dnbr_real`, `pct_real` | decimal | Curvas reales del simulador (solo para contrastar) |
| `alerta_est`, `alerta_real` | texto | `DNBR`, `PCT`, `DNBR+PCT` o vacío; solo si `segundo ≥ t_demanda` |
| `alertas_acumuladas` | entero | Alertas estimadas desde la demanda hasta `segundo` |
| `explicado` | booleano | Verdadero si es un instante explicado (hay fila en `explicaciones.csv`) |
| `aviso` | texto | Aviso consultivo (solo en la primera fila de cada corrida; el reporte y el JSON lo llevan completo) |

**Validaciones**: ninguna celda queda en blanco sin motivo (los vacíos tienen su causa en la regla de su campo); una fila con `segundo = t` solo usa datos hasta `t`; `procedimiento` es `ninguno` si `diagnostico` es `INCIERTO` o `SIN_DIAGNOSTICO` y `revision_humana` es verdadero en `INCIERTO`.

## Explicación de un instante explicado

Un registro por corrida, instante y clase explicada (dos clases si el diagnóstico es `INCIERTO`), con los campos de la «Explicación» de 015: `etapa` (`etapa1` o `etapa2`), `corrida`, `instante_s`, `diagnostico`, `firme`, `clase_explicada`, `metodo` (`shap` u `oclusion`), `motivo_metodo` (vacío si es el método pedido), `valor_base`, `probabilidad`, `aportes` (sensor → decimal firmado), `principales` (sensor, aporte, unidad, valor inicial, valor final, frase), `sin_destacado` y `frase_resumen`. La Etapa 2 con familia distinta de LOCA se publica con `diagnostico = NO_APLICA` y sin aportes.

**Validación**: `clase_explicada` es la que diagnostica la línea de tiempo en ese segundo (o una de las dos más probables si es `INCIERTO`); los valores citados coinciden con los datos de la corrida.

## Indicadores de diagnóstico por grupo

| Campo | Tipo | Regla |
|---|---|---|
| `familia_real`, `fase` | texto | Grupo: familia real de la corrida × `sin_falla`, `antes_falla` o `desde_falla` |
| `corridas` | entero | Corridas del grupo |
| `segundos` | entero | Segundos con diagnóstico (τ ≥ 5) |
| `correcto`, `abstencion`, `error_confianza_alta` | entero | Suman exactamente `segundos` |
| `proc_coincide`, `proc_ninguno`, `proc_distinto` | entero | Suman exactamente `segundos` |
| `sin_diagnostico` | entero | Segundos 0…4, aparte |

## Resultado por corrida

`corrida`, `clase_real`, `t_falla`, `fuente_falla`, `incierta`, `t_inicio_evento`, `t_demanda`, `t_decision_atws`, `decision_atws_final`, `tiempo_diagnostico_s` (008), `tiempo_atws_desde_demanda_s`, `primera_recomendacion_correcta_s`, `segundos_conflicto_atws`, `errores_confianza_alta_30s`, `explicaciones` (cuántas con SHAP y cuántas con oclusión).

## Contraste de alertas (una fila por corrida y tipo)

| Campo | Tipo | Regla |
|---|---|---|
| `corrida`, `clase_real`, `tipo` | texto | Tipo: `DNBR` o `PCT` |
| `t_demanda` | decimal o vacío | Instante de demanda de disparo |
| `segundos_alerta_est`, `segundos_alerta_real` | entero | Segundos con alerta desde la demanda |
| `aciertos`, `falsas_alarmas`, `omisiones` | entero | Segundos con ambas, solo la estimada, solo la real |
| `primera_est_s`, `primera_real_s` | decimal o vacío | Primer segundo de alerta |
| `alertas_antes_demanda` | entero | Debe ser 0 |

## Meta

`nombre`, `definicion` (texto exacto), `origen` (008, 005 o 009), `numerador`, `denominador`, `valor` (texto «n de m (p %)»), `cumple` (verdadero, falso o «sin datos») y, en la meta de diagnóstico y la de ATWS, `coincide_con_008` (comprobación cruzada). Las metas se miden «sobre la recomendación integrada»: el diagnóstico integrado de cada segundo es la familia de la Etapa 1 (≥ 0,80, o INCIERTO) y la decisión de ATWS es la de la regla, así que coinciden por construcción con las funciones de 008 sobre las mismas probabilidades; el reporte lo declara y `coincide_con_008` lo verifica.

## Limitación

`texto`, `alcance` (qué acota), `causa_verificada` (sí/no); si la causa no se ha verificado, el texto lo dice.

## Entidades del dominio (de la especificación)

Corrida de prueba, Segundo evaluado, Instante explicado, Recomendación integrada (= registro de línea de tiempo), Explicación asociada, Procedimiento esperado, Resumen de resultados (= indicadores + metas), Contraste de alertas y Limitación documentada.
