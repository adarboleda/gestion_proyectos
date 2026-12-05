# Tasks: Entrenar la FNN-SELU con penalización física

**Input**: Design documents from `specs/012-fnn-selu-fisica/`  
**Prerequisites**: `spec.md`, `plan.md`, `research.md`, `data-model.md`, `contracts/cli.md`, `contracts/salidas.md`  
**Tests**: `tests/estimador_termico/test_caracteristicas.py`, `tests/estimador_termico/test_modelo_entrenamiento.py`, `tests/estimador_termico/test_evaluacion_prediccion.py`, `tests/estimador_termico/test_estimador_cli.py`, `tests/estimador_termico/test_estimador_real.py`  
**Estado**: Completado

---

## Phase 1: Setup

- [x] T001 Modificar `pyproject.toml` agregando el script `entrenar-estimador-termico = "estimador_termico.cli:main"` y crear `src/estimador_termico/__init__.py`, `__main__.py` y `config.py`
- [x] T002 Crear `tests/estimador_termico/conftest.py` con fixtures de corridas sintéticas PWR 3L (`(300, 33)` con `DNBR` y `TPCT` realistas)

---

## Phase 2: User Story 1 - Características Causales y Transformación de DNBR

- [x] T003 [P] [US1] Crear `tests/estimador_termico/test_caracteristicas.py` probando extracción de 130 features causales, invarianza ante cambios futuros, transformación `log` y `acotado` sin valores negativos y escalado solo con entrenamiento
- [x] T004 [US1] Implementar `src/estimador_termico/caracteristicas.py`: `extraer_caracteristicas_causales`, `extraer_objetivos`, `transformar_objetivos`, `invertir_objetivos`, `ajustar_escalador` y `aplicar_escalador`

---

## Phase 3: User Story 2 & 3 - Arquitectura FNN-SELU, Penalización Física, Tiempos y Hardware

- [x] T005 [P] [US2] [US3] Crear `tests/estimador_termico/test_modelo_entrenamiento.py` probando FNN-SELU de 7 capas con inicialización LeCun normal, pérdida PINN, early stopping por `val_mse`, determinismo por semilla, tiempo por época y ficha de hardware
- [x] T006 [US2] Implementar `src/estimador_termico/modelo.py`: `FNNSELUTermica` de 7 capas (6 ocultas SELU + AlphaDropout configurable + LeCun normal + capa lineal de 2 salidas)
- [x] T007 [US2] [US3] Implementar `src/estimador_termico/entrenamiento.py`: `detectar_hardware`, `perdida_pinn`, `MuestrasTermicas`, `ResultadoEntrenamiento`, `entrenar` (con `duracion_s` por época y resumen de tiempos) y `predecir`

---

## Phase 4: User Story 4 - Evaluación, Inferencia Consultiva y CLI

- [x] T008 [P] [US4] Crear `tests/estimador_termico/test_evaluacion_prediccion.py` probando métricas físicas en validación/prueba, MAE en región `DNBR < 5.0`, 0 valores negativos, desglose por clase/corrida e inferencia consultiva con `cargar`
- [x] T009 [US4] Implementar `src/estimador_termico/evaluacion.py`: `evaluar_conjunto`, `construir_reporte` y `formatear_reporte`
- [x] T010 [US4] Implementar `src/estimador_termico/prediccion.py`: `EstimadorTermico` y `cargar` con aviso consultivo obligatorio
- [x] T011 [P] [US4] Crear `tests/estimador_termico/test_estimador_cli.py` probando publicación atómica de `modelo.pt`, `modelo.json`, `reporte.json` y `reporte.txt`, modos `log` y `acotado`, reproducibilidad y códigos de salida 0/1/3
- [x] T012 [US4] Implementar `src/estimador_termico/cli.py`: parser de argumentos, flujo completo sin fuga, publicación atómica y códigos de salida

---

## Phase 5: Validación Real, Documentación y Cierre

- [x] T013 Crear `tests/estimador_termico/test_estimador_real.py` y ejecutar `entrenar-estimador-termico` con el dataset real PWR 3L verificando 0 negativos, métricas, tiempo por época y hardware
- [x] T014 Actualizar `README.md`, ejecutar la suite completa de `pytest` confirmando 0 regresiones y verificar que no se modificaron paquetes ajenos en `src/`
