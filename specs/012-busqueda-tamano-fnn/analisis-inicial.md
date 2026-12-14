# Análisis inicial (speckit-analyze) — 012 Búsqueda del tamaño de la red FNN-SELU

**Fecha**: 2026-12-05 · **Artefactos**: spec.md, plan.md, tasks.md (31 tareas), research.md, data-model.md, contracts/, constitución v2.0.0

## Hallazgos

| ID | Categoría | Severidad | Ubicación | Resumen | Recomendación |
|----|-----------|-----------|-----------|---------|---------------|
| C1 | Cobertura | MEDIUM | spec.md Edge Cases; contracts/cli.md (código 1); tasks.md T018 | Las salidas de error con código 1 por reparto con fuga, falta de corridas usables (ErrorDatos) o ninguna configuración válida no tienen prueba; T018 solo prueba argumentos inválidos y la falta de PyTorch | Ampliar T018: reparto que no pasa `verificar_reparto`, origen sin corridas usables y todas las configuraciones fallidas → código 1 sin crear la salida |
| A1 | Ambigüedad | MEDIUM | spec.md FR-008 | El «error combinado global» no dice con qué σ se normaliza; solo research.md R5 y data-model.md lo definen (σ global del entrenamiento) | Precisar en FR-008 que cada región usa la σ de su objetivo en esa región de las corridas de entrenamiento de la partición |
| P1 | Constitución (Commits) | MEDIUM | tasks.md T026; constitución, regla de commits | T026 amplía `reporte.py` y `cli.py` creados en T022 y cambiará líneas existentes (el diccionario de archivos a publicar); en 008 un commit así quedó sin trailer `Causa:` | Añadir a T026 que su commit lleve `Causa: requisito` (US3 amplía las salidas) |
| L1 | Cobertura | LOW | contracts/salidas.md §7 (reporte); tasks.md T018/T024 | La sección de configuraciones o particiones fallidas del reporte no tiene prueba | Añadir a T024 un caso con una configuración fallida que aparece en el reporte y en `particiones.csv` con estado «fallido» |

## Cobertura de requisitos

| Requisito | ¿Tarea? | Tareas | Notas |
|---|---|---|---|
| FR-001 reparto 004 verificado | Sí | T022, T028 | Error de verificación sin prueba (C1) |
| FR-002 5 particiones por grupos | Sí | T006, T012, T018, T028 | |
| FR-003 objetivos y entradas causales | Sí | T005, T011 | |
| FR-004 escalado solo con entrenamiento | Sí | T007, T013 | |
| FR-005 / FR-005a cuadrícula y referencia | Sí | T003, T007, T013 | |
| FR-006 región de plena potencia | Sí | T005, T011 | |
| FR-007 métricas por partición | Sí | T008, T009, T014, T015 | |
| FR-008 regla de elección | Sí | T017, T020 | A1 |
| FR-009 elección global y referencia | Sí | T017, T020, T022 | |
| FR-010 prueba una vez | Sí | T018, T021 | |
| FR-011 salidas | Sí | T022, T024, T026 | L1 |
| FR-012 un comando, reproducible, atómico | Sí | T024, T030 | |
| FR-013 origen intacto, sin NPPAD | Sí | T028 | |
| SC-001 … SC-006 | Sí | T018, T024, T028, T030 | SC-005 se mide en T030 |

**Alineación con la constitución**: sin violaciones; P1 es preventivo.

**Tareas sin requisito**: ninguna.

## Métricas

- Requisitos funcionales: 14 (FR-001…FR-013 y FR-005a); criterios de éxito: 6
- Tareas: 31
- Cobertura: 100 % de los requisitos con al menos una tarea
- Ambigüedades: 1 · Duplicados: 0 · Problemas críticos: 0

## Próximas acciones

Sin problemas críticos: se puede pasar a `/speckit-implement`. Se recomienda aplicar antes C1, A1, P1 y L1, que son cambios pequeños en spec.md y tasks.md.

## Correcciones aplicadas (2026-12-06)

El responsable aprobó las cuatro: C1 (T018 amplía los casos con código 1), A1 (FR-008 define la σ del error global), P1 (T026 exige `Causa: requisito`) y L1 (T024 prueba la sección de fallidas).
