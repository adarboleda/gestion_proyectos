# Tasks: Explicaciones contrafácticas

**Input**: Design documents from `specs/016-explicaciones-contrafacticas/`  
**Prerequisites**: `spec.md`, `plan.md`, `research.md`, `data-model.md`, `contracts/cli.md`, `contracts/salidas.md`  
**Tests**: `tests/contrafacticos/test_perfiles.py`, `tests/contrafacticos/test_motor_contrafactico.py`, `tests/contrafacticos/test_contrafacticos_evaluacion.py`, `tests/contrafacticos/test_contrafacticos_cli.py`, `tests/contrafacticos/test_contrafacticos_real.py`  
**Estado**: Completado

---

## Phase 1: Setup

- [x] T001 Actualizar `pyproject.toml` (script `explicar-contrafacticos = "contrafacticos.cli:main"`), añadir `resultados_contrafacticos/` a `.gitignore`, y crear `src/contrafacticos/__init__.py`, `__main__.py` y `config.py`
- [x] T002 Crear `tests/contrafacticos/conftest.py` con fixtures de corridas sintéticas PWR 3L y modelos compatibles con `Clasificador` de Etapa 1

---

## Phase 2: User Story 3 - Perfiles sin Fuga desde Entrenamiento

- [x] T003 [P] [US3] Crear `tests/contrafacticos/test_perfiles.py` probando construcción de perfiles `(30, 26)` solo con entrenamiento, detección de fuga (`ErrorFuga`) y omisión de familias sin muestras
- [x] T004 [US3] Implementar `src/contrafacticos/perfiles.py`: `PerfilesClase` y `construir_perfiles`

---

## Phase 3: User Story 1 & 2 - Motor Contrafáctico (`k = 1..max_variables`) y Mapeo EOP

- [x] T005 [P] [US1] [US2] Crear `tests/contrafacticos/test_motor_contrafactico.py` probando cambio de procedimiento con `k=1`, `k=2`, combinaciones de más de dos variables (`k=3` y `k=4`), respaldo a abstención, caso `no_encontrado`, causalidad estricta, unidades físicas y nota ATWS
- [x] T006 [US1] [US2] Implementar `src/contrafacticos/motor.py`: `MotorContrafactico`, ranking de sensibilidad individual, búsqueda progresiva `k = 1..max_variables` vectorizada por `alpha`, deltas físicos con catálogo y narrativa en español

---

## Phase 4: User Story 4 - Evaluación, Reportes y CLI

- [x] T007 [P] [US4] Crear `tests/contrafacticos/test_contrafacticos_evaluacion.py` probando evaluación sobre prueba, comparación `k <= 2` vs `k <= max_variables`, latencia y serialización JSON/TXT/CSV
- [x] T008 [US4] Implementar `src/contrafacticos/evaluacion.py`: `evaluar_prueba`
- [x] T009 [US4] Implementar `src/contrafacticos/reporte.py`: `construir_reporte_json`, `formatear_reporte_texto`, `formatear_csv`
- [x] T010 [P] [US4] Crear `tests/contrafacticos/test_contrafacticos_cli.py` probando `explicar-contrafacticos`, publicación atómica, determinismo, `--max-variables` y códigos 0/1/3
- [x] T011 [US4] Implementar `src/contrafacticos/cli.py`: parser, pipeline, publicación atómica y códigos de salida

---

## Phase 5: Validación Real, Documentación y Cierre

- [x] T012 Crear `tests/contrafacticos/test_contrafacticos_real.py` (con skip si falta dataset PWR 3L o modelo Etapa 1)
- [x] T013 Entrenar Etapa 1 si falta `modelos/etapa1`, ejecutar `explicar-contrafacticos` sobre PWR 3L real (`--max-variables 5`), verificar ganancia `k > 2` y correr `pytest tests/contrafacticos -v` con `IANUCLEAR_DATOS`
- [x] T014 Actualizar `README.md`, ejecutar suite completa `pytest tests -q` confirmando 0 regresiones y verificar `git diff --stat main -- src/` vacío
