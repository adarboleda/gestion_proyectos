# Auditoría de la funcionalidad `016-explicaciones-contrafacticas`

**Fecha**: 2026-12-14 · **Rama**: `016-explicaciones-contrafacticas`  
**Fuentes**: [analisis-inicial.md](analisis-inicial.md) (`/speckit-analyze`), `/speckit-converge`, código en `src/contrafacticos/`, pruebas en `tests/contrafacticos/`, ejecución real sobre PWR 3L y `speckit-metricas`.

---

## 1. Resumen

- **Análisis inicial**: 0 hallazgos bloqueantes, cobertura al 100 % entre requisitos, plan y tareas.
- **Convergencia (`/speckit-converge`)**: **`converged`** en la 1.ª pasada. 14/14 tareas completadas (`[x]`), 0 brechas pendientes.
- **Pruebas**:
  - `tests/contrafacticos/`: **9 pruebas pasando al 100 %** (incluyendo `test_explicar_contrafacticos_con_dataset_real` sobre PWR 3L real con `IANUCLEAR_DATOS`).
  - Suite completa del repositorio: **634 pasadas, 37 omitidas, 0 fallos** (en sandbox donde los tests de datos externos se omiten).
  - `git diff --stat main -- src/`: **0 archivos modificados** fuera de `src/contrafacticos/`.
- **Resultados reales sobre `PWR 3L` (`explicar-contrafacticos --max-variables 5`)**:
  - Perfiles de entrenamiento sin fuga: `{'NORM': 13, 'LOCA': 25, 'TRANS': 25}` (63 corridas de entrenamiento).
  - Instantes evaluados en prueba: **23** (`10` corridas de evento × 2 instantes `+10 s`, `+30 s` + `3` corridas `NORM` en `t = 60 s`).
  - Contrafácticos encontrados: **23 de 23 (100,0 %)** (`22` cambios firmes de procedimiento EOP + `1` paso a abstención `INCIERTO`).
  - **Comparación `k <= 2` vs combinaciones de más de dos variables (`k <= 5`)**:
    - Con hasta 2 variables (`k <= 2`): **78,3 %** (`18/23`, `17` cambios firmes).
    - Con más de 2 variables (`k <= 5`): **100,0 %** (`23/23`, `22` cambios firmes).
    - Ganancia adicional con `k > 2`: **+21,7 %** (**5** casos sin solución en `k <= 2` resueltos exclusivamente gracias a `k >= 3`, más `R95 t=80` resuelto con `k=3` como abstención y `R95 t=60` con `k=5`, distribución total: `{'1': 15, '2': 2, '3': 4, '4': 1, '5': 1}`).
  - Latencia por explicación: mediana **10,3 ms**, p95 **25,6 ms**, máxima **31,5 ms**.
- **Criterios de éxito (`SC-001`–`SC-005`)**:
  - `SC-001` (100 % de contrafácticos encontrados verificados al re-evaluar): **CUMPLE** (`23/23` verificados).
  - `SC-002` (Resuelve combinaciones `k >= 3` y reporta ganancia frente a `k <= 2`): **CUMPLE** (`6` casos con `k = 3..5`, `+21,7 %` cobertura).
  - `SC-003` (0 fuga de datos y causalidad estricta verificadas): **CUMPLE**.
  - `SC-004` (Reproducibilidad exacta de JSON y CSV): **CUMPLE**.
  - `SC-005` (Ejecución < 2 min en CPU sin tocar otros paquetes de `src/`): **CUMPLE** (~15 s en total).

---

## 2. Cobertura de requisitos

| Requisito | Tareas | Pruebas |
|---|---|---|
| `FR-001` | T001, T006, T011, T014 | `test_motor_contrafactico`, `test_contrafacticos_cli`, `git diff` |
| `FR-002` | T003, T004 | `test_perfiles::test_construir_perfiles_solo_usa_entrenamiento`, `test_perfiles::test_rechaza_fuga_entre_train_y_test` |
| `FR-003` | T005, T006 | `test_motor_contrafactico::test_cambio_procedimiento_k1_y_deltas_en_unidades_fisicas` |
| `FR-004` | T005, T006 | `test_motor_contrafactico::test_respaldo_abstencion_y_no_encontrado_y_causalidad` |
| `FR-005` | T005, T006 | `test_motor_contrafactico::test_combinacion_mas_de_dos_variables_k3`, `test_contrafacticos_real` |
| `FR-006` | T005, T006 | `test_motor_contrafactico` |
| `FR-007` | T005, T006, T012 | `test_motor_contrafactico`, `test_contrafacticos_real` |
| `FR-008` | T005, T006 | `test_motor_contrafactico::test_respaldo_abstencion_y_no_encontrado_y_causalidad` |
| `FR-009` | T005, T006 | `test_motor_contrafactico` |
| `FR-010` | T007, T008, T009 | `test_contrafacticos_evaluacion` |
| `FR-011` | T007, T008, T009 | `test_contrafacticos_evaluacion` |
| `FR-012` | T001, T006, T009 | `test_motor_contrafactico`, `test_contrafacticos_evaluacion` |
| `FR-013` | T001, T010, T011 | `test_contrafacticos_cli` |
| `FR-014` | T002–T014 | `tests/contrafacticos/` (`9/9`) y suite global (`634 passed`) |
