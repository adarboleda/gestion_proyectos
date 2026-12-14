# Feature Specification: Latencia extremo a extremo del ciclo PWR 3L

**Feature Branch**: `013-latencia-extremo-a-extremo`
**Tarea**: KAN-31 «Evaluación de márgenes térmicos y latencia de extremo a extremo»
**Responsable**: Marcelo Acuña
**Estado**: Reconstruida a posteriori (retroactiva). La implementación se hizo antes de redactar esta especificación; aquí queda documentada.
**Input**: "Medir el tiempo del ciclo completo (normalización, diagnóstico, estadísticos y estimación térmica) e indicar el hardware."

---

## User Scenarios & Testing

### User Story 1 - Medir la latencia del ciclo completo sobre el conjunto de prueba (Prioridad: P1)

Un ingeniero quiere saber cuánto tarda el sistema en producir una recomendación completa en cada segundo de una corrida PWR 3L: el diagnóstico de la Etapa 1, el de la Etapa 2 cuando aplica, los estadísticos causales y la estimación térmica con su normalización.

**Por qué es prioritaria**: el objetivo del proyecto es un sistema que avise a tiempo al operador. Sin una medida de latencia no se puede afirmar que el ciclo cabe en el paso de muestreo de 1 s.

**Prueba independiente**: ejecutar `medir-latencia` sobre el conjunto de prueba y comprobar que genera `latencia.json` y `latencia.txt` con una fila por etapa, el total y la ficha de hardware.

**Escenarios de aceptación**:
1. **Dado** los modelos publicados de Etapa 1, Etapa 2 y estimador térmico, **cuando** se ejecuta `medir-latencia`, **entonces** se miden todos los instantes válidos (t ≥ 4 s) de cada corrida de prueba y se publica un reporte con p50, p95, p99 y máximo por etapa.
2. **Dado** que la Etapa 2 solo se ejecuta cuando la Etapa 1 recomienda LOCA, **cuando** se mide, **entonces** el total del flujo real usa la recomendación real, y el peor caso (forzando LOCA) se reporta aparte sin sumarse al total.
3. **Dado** que falta algún modelo o los datos no coinciden, **cuando** se ejecuta el comando, **entonces** termina con código 1 y un mensaje que nombra lo que falta.

### Edge Cases

- Las corridas NORM de prueba no tienen canales PWR/PWNT de rama, así que quedan fuera de la medición de Etapa 2. La medición cubre solo las corridas con canales (LOCA, LOCAC, ATWS, TRIP_OK).
- Los primeros 4 s de cada corrida no tienen ventana válida para la Etapa 1 (TAU_MIN_S = 5), y se excluyen.
- El primer ciclo ejecutado es de calentamiento y no entra en las estadísticas.

## Requirements

- **FR-001**: El comando `medir-latencia` MUST medir por separado: diagnóstico Etapa 1 (incluye su normalización), diagnóstico Etapa 2, estadísticos causales, y normalización más estimación térmica.
- **FR-002**: El total MUST sumar solo las etapas del flujo real; el peor caso de la Etapa 2 MUST reportarse aparte.
- **FR-003**: El reporte MUST incluir la ficha de hardware (dispositivo, CPU, núcleos lógicos, versiones de Python y PyTorch) y la nota consultiva.
- **FR-004**: El comando MUST leer las corridas crudas en solo lectura y no modificar el dataset.
- **FR-005**: Las salidas MUST publicarse en `resultados_latencia/` como `latencia.json` y `latencia.txt`.
- **FR-006**: La medición MUST usar los mismos caminos de cálculo que el uso real (`clasificar`, `extraer_caracteristicas_causales`, `aplicar_escalador`, red, `invertir_objetivos`); la prueba MUST comprobar que la estimación coincide con `EstimadorTermico.estimar`.

## Success Criteria

- **SC-001**: El total del flujo real tiene un p95 medido y reportado; en la ejecución de referencia es de 2.95 ms en CPU.
- **SC-002**: El reporte deja claro que la medición es de cómputo en CPU y no de hardware de planta.
- **SC-003**: Las pruebas automáticas del módulo pasan (5 pruebas) y la suite completa del repositorio pasa sin fallos.

## Assumptions

- Las series de entrada del conjunto de prueba vienen de `X_test.npy`. El tiempo de cómputo no depende de los valores, así que la medición no sirve para evaluar precisión.
- El estimador térmico usado es una corrida nueva con el CLI de 012 (`--modo-dnbr log`). Sus pesos pueden diferir de la corrida de 012, pero la latencia depende de la arquitectura y no de los pesos.
- La medición es en CPU de un equipo de escritorio, sin GPU, y no representa el hardware de planta.
