# Auditoría de la funcionalidad `012-fnn-selu-fisica`

**Fecha**: 2026-12-05 · **Rama**: `012-fnn-selu-fisica`  
**Fuentes**: [analisis-inicial.md](analisis-inicial.md) (`/speckit-analyze`), `/speckit-converge`, código en `src/estimador_termico/`, pruebas en `tests/estimador_termico/`, ejecución real sobre PWR 3L y `speckit-metricas`.

---

## 1. Resumen

- **Análisis inicial**: 0 hallazgos bloqueantes, cobertura al 100 % antes de implementar.
- **Convergencia (`/speckit-converge`)**: **`converged`** en la 1.ª pasada. 14/14 tareas completadas (`[x]`), 0 brechas pendientes.
- **Pruebas**:
  - `tests/estimador_termico/`: **13 pruebas pasando al 100 %** (incluyendo integración con dataset real `PWR 3L` vía `IANUCLEAR_DATOS`).
  - Suite completa del repositorio: **451 pasadas, 20 omitidas, 0 fallos**.
  - `git diff --stat main -- src/`: **0 archivos modificados** fuera de `src/estimador_termico/`.
- **Resultados reales sobre `PWR 3L` (`--modo-dnbr log`, 40 épocas, semilla 42)**:
  - Hardware: CPU (`AMD64 Family 25 Model 117 Stepping 2, AuthenticAMD`), 12 núcleos lógicos, 6 hilos PyTorch, Windows 11, Python 3.12.15, PyTorch 2.15.0+cpu, GPU `None`.
  - Tiempos: total **9.4688 s** (media **0.2367 s/época**, mín **0.1982 s**, máx **0.3069 s**; mejor época 38 con `val_mse=0.022115`).
  - Validación (15 corridas): DNBR R² = **0.9941**, DNBR < 5.0 MAE = **0.5128**, error DNBR mín medio = **0.1820**, PCT MAE = **5.2809 °C**, PCT R² = **0.9936**, **0 valores negativos**, **0 violaciones piso físico (< 1.0)**.
  - Prueba (13 corridas): DNBR R² = **0.9771**, DNBR < 5.0 MAE = **2.9761** (`LOCA=0.0530`, `LOCAC=0.0800`, `NORM=0.0444`), error DNBR mín medio = **0.0929**, PCT MAE = **4.9734 °C**, PCT R² = **0.9872**, error PCT máx medio = **0.9379 °C**, **0 valores negativos**, **0 violaciones piso físico (< 1.0)**.
- **Verificación alternativa `--modo-dnbr acotado` (`[1.0, 5.0]`, 20 épocas)**:
  - Tiempo total **4.545 s** (media **0.227 s/época**); en prueba DNBR < 5.0 MAE = **0.0580**, error DNBR mín medio = **0.0195**, PCT MAE = **5.0712 °C** (R² = **0.9938**), **0 valores negativos**, **0 violaciones piso físico**.
- **Criterios de éxito (`SC-001`–`SC-005`)**:
  - `SC-001` (0 valores negativos de DNBR en val y test en ambos modos): **CUMPLE**.
  - `SC-002` (Error en región `DNBR < 5.0` y PCT reportados sin fuga): **CUMPLE**.
  - `SC-003` (Tiempo por época y hardware registrados en JSON): **CUMPLE**.
  - `SC-004` (Reproducibilidad exacta con semilla 42): **CUMPLE**.
  - `SC-005` (Ejecución < 10 min en CPU sin tocar paquetes ajenos de `src/`): **CUMPLE** (9.47 s).

---

## 2. Cobertura de requisitos

| Requisito | Tareas | Pruebas |
|---|---|---|
| `FR-001` | T001, T012, T014 | `test_estimador_cli`, `test_estimador_real` |
| `FR-002` | T003, T004 | `test_caracteristicas::test_dimension_130_y_causalidad_estricta` |
| `FR-003` | T003, T004, T012 | `test_caracteristicas::test_extraer_objetivos_y_escalado_con_piso`, `test_estimador_cli` |
| `FR-004` | T005, T006 | `test_modelo_entrenamiento::test_arquitectura_fnn_selu_7_capas_e_inicializacion_lecun` |
| `FR-005` | T003, T004, T011, T012 | `test_caracteristicas`, `test_estimador_cli` |
| `FR-006` | T003, T004, T008, T009 | `test_caracteristicas`, `test_evaluacion_prediccion`, `test_estimador_real` |
| `FR-007` | T005, T007 | `test_modelo_entrenamiento::test_perdida_pinn_penaliza_bajo_piso_fisico_en_ambos_modos` |
| `FR-008` | T005, T007 | `test_modelo_entrenamiento::test_detectar_hardware_y_entrenamiento_determinista_con_tiempos` |
| `FR-009` | T005, T007, T011, T012 | `test_estimador_cli::test_cli_publica_artefactos_y_es_reproducible_en_log_y_acotado` |
| `FR-010` | T005, T007 | `test_modelo_entrenamiento`, `test_estimador_real` |
| `FR-011` | T008, T009 | `test_evaluacion_prediccion::test_evaluar_conjunto_y_region_critica_y_formateo` |
| `FR-012` | T008, T010 | `test_evaluacion_prediccion::test_cargar_y_predecir_consultivo` |
| `FR-013` | T001, T011, T012 | `test_estimador_cli` |
| `FR-014` | T002–T014 | `tests/estimador_termico/` (13/13) y suite global (`451 passed`) |
