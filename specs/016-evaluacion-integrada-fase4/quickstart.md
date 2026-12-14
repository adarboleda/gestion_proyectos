# Guía rápida: evaluación integrada de la Fase 4 (016)

## Requisitos

- Entorno del proyecto con el extra `modelo` (PyTorch) y, opcional, `explicabilidad` (SHAP): `uv pip install -e ".[modelo,explicabilidad]"`.
- Datos de PWR 3L: variable `IANUCLEAR_DATOS` apuntando a la carpeta que contiene `PWR 3L`.
- Tres modelos guardados en `modelos/` (no se versionan), entrenados con la misma semilla y los mismos datos:

```powershell
$env:IANUCLEAR_DATOS = "D:/Personal/IANuclear"
.venv\Scripts\entrenar-etapa1.exe --origen "$env:IANUCLEAR_DATOS/PWR 3L" --salida modelos\etapa1
.venv\Scripts\entrenar-etapa2.exe --origen "$env:IANUCLEAR_DATOS/PWR 3L" --salida modelos\etapa2
.venv\Scripts\entrenar-estimador-termico.exe --origen "$env:IANUCLEAR_DATOS/PWR 3L" --salida modelos\estimador_termico
```

## Ejecutar

```powershell
.venv\Scripts\evaluar-fase4.exe --origen "$env:IANUCLEAR_DATOS/PWR 3L"
```

Publica los ocho archivos de [contracts/salidas.md](contracts/salidas.md) en `resultados_evaluacion_fase4/` e imprime el reporte.

## Escenarios de validación

1. **Cobertura**: `linea_tiempo.csv` tiene una fila por corrida de prueba y segundo (3 900 con los datos actuales) y `explicaciones.csv` una explicación por instante explicado.
2. **ATWS causal**: en una corrida ATWS, `decision_atws` pasa de `sin demanda` a `en espera` y a `posible ATWS` sin saltarse la espera, y `procedimiento` no contiene `FR-S.1` antes de ese segundo.
3. **Sin fuga**: `pytest tests/evaluacion_fase4` comprueba que una corrida de prueba en entrenamiento o validación se rechaza sin publicar nada, y que la recomendación en `t` no cambia al alterar filas posteriores.
4. **Suma exacta**: en `resumen_familias.csv`, `correcto + abstencion + error_confianza_alta` y `proc_coincide + proc_ninguno + proc_distinto` valen `segundos` en todos los grupos.
5. **Coincidencia con 008**: las metas `diagnostico_10s` y `atws_3s` del reporte coinciden con `medir-tiempo-deteccion` sobre la misma partición de prueba.
6. **Reproducibilidad**: dos ejecuciones con la misma semilla dan archivos idénticos salvo `tiempos.csv`.
7. **Respaldo**: `evaluar-fase4 --sin-shap` publica lo mismo con todas las explicaciones por oclusión y lo declara.
8. **Falla segura**: sin `modelos/estimador_termico` termina con código 1, un mensaje que dice cómo obtenerlo y sin crear la carpeta de salida.

## Resultados con datos reales

Ejecución del 2026-12-14 con los datos reales de PWR 3L (`evaluar-fase4 --origen 'D:/Personal/IANuclear/PWR 3L' --salida resultados_evaluacion_fase4`, semilla 42, código de salida 0, SHAP 0.54.1). Las cifras salen de `reporte.txt` y `resumen.json` de esa ejecución; no se editaron a mano. Con solo **13 corridas de prueba** (3 NORM, 5 LOCA o LOCAC, 5 transitorios) las proporciones son orientativas, no estadísticas.

### Tiempo y reproducibilidad (SC-008)

- Tiempo total medido por el propio comando: **27,2 s** (≈ 35 s de reloj de pared incluida la carga de los datos); la meta era menos de 10 minutos.
- Dos ejecuciones seguidas con la misma semilla dieron los mismos siete archivos; solo `tiempos.csv` cambia (depende de la máquina).

### Recomendación frente a la clase real (segundos con diagnóstico, τ ≥ 5 s)

| Familia real | Fase | Corridas | Segundos | Correcto | Abstención | Error con p ≥ 0,80 | Procedimiento coincide | Procedimiento distinto |
|---|---|---|---|---|---|---|---|---|
| LOCA | antes de la falla | 5 | 175 | 0 | 175 | 0 | 0 | 0 |
| LOCA | desde la falla | 5 | 1 300 | 765 | 535 | 0 | 765 | 0 |
| NORM | sin falla | 3 | 885 | 446 | 439 | 0 | 446 | 0 |
| TRANS | antes de la falla | 5 | 132 | 0 | 132 | 0 | 0 | 0 |
| TRANS | desde la falla | 5 | 1 343 | 1 263 | 80 | 0 | 1 225 | 38 |

Lectura honesta: no hay ningún error con alta confianza, pero a costa de abstenerse mucho (439 de 885 segundos NORM, 50 %, y 535 de 1 300 segundos LOCA posteriores a la falla, 41 %): en NORM la Etapa 1 queda cerca de 0,79 de probabilidad y no llega al umbral de 0,80.

### Metas heredadas de 008 y 009

| Meta | Resultado | Estado |
|---|---|---|
| Diagnóstico correcto en ≤ 10 s desde la falla (008) | 5 de 10 (50 %) | **no cumple** |
| ATWS reconocido por la regla en ≤ 3 s desde la demanda (008) | 3 de 3 (100 %) | cumple |
| Sin errores de confianza alta (005 y 009) | 13 de 13 corridas sin error | cumple |

Las definiciones están en el `reporte.txt` y en `resumen.json` (`metas`); las dos primeras coinciden con las funciones de 008 sobre las mismas probabilidades (`coincide_con_008 = true`, también comprobado por una prueba de integración). Un NORM diagnosticado con p ≥ 0,80 después de la falla cuenta como error; en el conjunto de prueba no ocurrió. En la Etapa 2 ninguna corrida tuvo una rama equivocada con p ≥ 0,80.

### Regla de ATWS, Etapa 2 y alertas térmicas

- **Regla de ATWS**: reconoció 3 de 3 ATWS y 0 falsas alarmas en las 10 corridas restantes. Hay 73 segundos de **conflicto** (la regla dice «posible ATWS» y la Etapa 1 no diagnostica TRANS), todos en R96; se registran sin resolverlos y la tabla de 014 se mantiene fija.
- **Etapa 2** (1 300 segundos de LOCA o LOCAC posteriores a la falla): 765 segundos terminan en `UNCERTAIN`, 535 no se ejecutaron porque la Etapa 1 no diagnosticó LOCA y 0 dieron rama correcta o equivocada. Es coherente con el reporte propio de 009, donde la Etapa 2 tampoco decide con confianza; no es un defecto de esta funcionalidad.
- **Alertas térmicas** (límites propuestos DNBR < 1,3 y PCT > 1204 °C, sin validar con la experta): 9 de 13 corridas tienen demanda de disparo, pero **ninguna corrida alcanza los límites, ni con la estimación ni con las curvas reales** (desde la demanda: DNBR real mínimo 1,733 y estimado mínimo 1,426; PCT real máximo 552,4 °C y estimado máximo 548,2 °C). Aciertos, falsas alarmas y omisiones valen 0: el contraste no tiene casos positivos y **no demuestra que las alertas funcionen**.
- **Procedimiento «distinto»** (38 s en TRANS): se esperaba FR-S.1 desde la falla en las corridas ATWS, pero la regla solo decide tras la demanda de disparo más su espera; es una limitación de la comparación, documentada en el reporte.

### Explicaciones

23 instantes explicados en la Etapa 1 (+10 s y +30 s del inicio del evento; t = 60 s en NORM) y 2 en la Etapa 2, 35 explicaciones con SHAP y 0 por oclusión; ninguno de los instantes esperados quedó fuera de las 300 filas. De los 23 instantes de la Etapa 1, 15 tienen diagnóstico firme y 8 son `INCIERTO` (en esos casos se explica la clase más probable y se dice que no hay diagnóstico firme). Las 4 explicaciones de la Etapa 2 son `UNCERTAIN`. Los sensores citados son los que empujan la decisión del modelo, no la causa física.

### Comprobación manual (SC-005)

Se revisó a mano, con un script aparte que no usa el código de `evaluacion_fase4`:

- **Conteos del resumen**: los cinco grupos de `resumen_familias.csv` se recontaron desde `linea_tiempo.csv` (segundos desde τ ≥ 5, correctos y abstenciones) y coinciden exactamente (p. ej., LOCA desde la falla: 1 300 segundos, 765 correctos, 535 abstenciones).
- **Una corrida por clase** (línea de tiempo completa de 300 filas): **R33** (NORM): 154 NORM, 141 INCIERTO, 5 sin diagnóstico, siempre `sin demanda` y procedimiento `ninguno`; **R44** (LOCA): 232 LOCA y 63 INCIERTO, procedimiento E-1+ES-1.2 en los 232 segundos con LOCA y `sin ATWS` tras la espera; **R29** (ATWS): 294 TRANS, `FR-S.1` en los 263 segundos con `posible ATWS` y E-0 antes; **R103** (TRIP_OK): 249 TRANS con E-0 y `sin ATWS` tras la espera.
- **Valores citados**: en R19, R29, R33, R44 y R103 (28 valores de sensores en los instantes explicados de la Etapa 1), el valor inicial y el final de cada frase coinciden con el dato de la corrida (último segundo y 29 segundos antes; en t = 13 de R29 la ventana empieza en 0), y el diagnóstico de la explicación coincide con el de la línea de tiempo en ese segundo. Una prueba de integración repite la comprobación del valor final para todos los sensores explicados.
- Una primera comparación mía falló en R29 en t = 13 por un error del propio script (índice negativo); al corregirlo coincidieron los 28 valores. No fue un defecto del producto.
