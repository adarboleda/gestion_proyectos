# Feature Specification: Mapeo EOP determinista y alertas térmicas

**Feature Branch**: `014-mapeo-eop-alertas`
**Tarea**: KAN-32 «Mapeo EOP determinista y alertas térmicas»
**Responsable**: Marcelo Acuña
**Entrada**: «Tabla fija de diagnóstico a procedimiento (E-0, E-1, ES-1.2, FR-S.1) y alertas térmicas calculadas solo sobre el tramo posterior al disparo, para que no salten en todas las secuencias.»

## User Scenarios & Testing

### User Story 1 - Recomendar el procedimiento de emergencia según el diagnóstico (Prioridad: P1)

Un operador recibe, en cada segundo, la familia del evento que estima la Etapa 1 y, cuando corresponde, si la regla de ATWS detecta una demanda de disparo sin caída de flujo. El sistema debe proponer un procedimiento EOP fijo y explicable.

**Prueba independiente**: para cada combinación de familia y decisión de ATWS, comprobar que la tabla devuelve el mismo procedimiento.

**Escenarios de aceptación**:
1. **Dado** familia NORM, **cuando** se aplica la tabla, **entonces** no se recomienda ningún procedimiento.
2. **Dado** familia LOCA, **cuando** se aplica la tabla, **entonces** se recomienda E-1 seguido de ES-1.2.
3. **Dado** familia TRANS con decisión «posible ATWS», **entonces** se recomienda FR-S.1.
4. **Dado** familia TRANS sin decisión de ATWS, **entonces** se recomienda E-0.
5. **Dado** familia INCIERTO (la Etapa 1 se abstiene), **entonces** no se recomienda procedimiento y se marca revisión humana.

### User Story 2 - Alertas térmicas solo después del disparo (Prioridad: P1)

El estimador térmico (012) da DNBR y PCT en cada segundo. Una alerta térmica solo es válida después de la demanda de disparo; antes no debe aparecer, para no disparar avisos en operación normal.

**Escenarios de aceptación**:
1. **Dado** una corrida sin demanda de disparo (NORM), **entonces** no hay alertas térmicas.
2. **Dado** una caída de DNBR por debajo del límite **antes** de la demanda, **entonces** no se emite alerta.
3. **Dado** una caída de DNBR por debajo del límite **después** de la demanda, **entonces** se emite una alerta con su instante.
4. **Dado** una PCT por encima del límite después de la demanda, **entonces** se emite una alerta de PCT.

## Requirements

- **FR-001**: La tabla diagnóstico → procedimiento MUST ser fija (no aprendida) y estar en `src/mapeo_eop/config.py`.
- **FR-002**: La alerta de DNBR MUST activarse cuando DNBR < `DNBR_LIMITE`; la de PCT, cuando PCT > `PCT_LIMITE`.
- **FR-003**: Las alertas MUST considerar solo los instantes t ≥ instante de demanda de disparo.
- **FR-004**: Los umbrales y la tabla MUST marcarse como propuesta pendiente de validación con la experta.
- **FR-005**: El reporte MUST incluir el aviso consultivo: el sistema recomienda, el operador decide.

## Success Criteria

- **SC-001**: Las pruebas de tabla y de ventana de alertas pasan.
- **SC-002**: La medición sobre el conjunto de prueba publica, por corrida, el procedimiento inicial, la decisión de ATWS y las alertas posteriores al disparo.

## Assumptions

- La familia la da la Etapa 1 (005); la decisión de ATWS, la regla de 006 (`resultados_regla_atws/evaluacion.csv`); el instante de demanda, la misma regla (`t_demanda`).
- DNBR y PCT vienen del estimador térmico de 012 (`modelos/estimador_termico`).
- **Límites propuestos, no validados**: DNBR < 1.30 y PCT > 1204 °C. Deben validarse con la experta (KAN-37 pide lo mismo).
- **Tabla EOP propuesta, no validada**: NORM sin procedimiento; LOCA → E-1 y ES-1.2; TRANS con ATWS → FR-S.1; TRANS sin ATWS → E-0.
