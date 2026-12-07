# Análisis Inicial de Cobertura y Riesgos: `012-fnn-selu-fisica`

**Fecha**: 2026-12-05 · **Rama**: `012-fnn-selu-fisica`  
**Artefactos revisados**: `spec.md`, `plan.md`, `research.md`, `data-model.md`, `contracts/`, `tasks.md`

---

## 1. Matriz de Cobertura Requisitos ↔ Plan ↔ Tareas

| Requisito | Módulo objetivo | Tareas | Pruebas asignadas |
|---|---|---|---|
| `FR-001` (Dominio PWR 3L aislado) | `config.py`, `cli.py` | T001, T012, T014 | `test_estimador_cli.py`, `test_estimador_real.py` |
| `FR-002` (130 features causales) | `caracteristicas.py` | T003, T004 | `test_caracteristicas.py` |
| `FR-003` (Reparto y escalado sin fuga) | `caracteristicas.py`, `cli.py` | T003, T004, T012 | `test_caracteristicas.py`, `test_estimador_cli.py` |
| `FR-004` (FNN-SELU 7 capas + LeCun) | `modelo.py` | T005, T006 | `test_modelo_entrenamiento.py` |
| `FR-005` (Modos `log` y `acotado`) | `caracteristicas.py`, `cli.py` | T003, T004, T011, T012 | `test_caracteristicas.py`, `test_estimador_cli.py` |
| `FR-006` (0 negativos en DNBR físico) | `caracteristicas.py`, `evaluacion.py` | T003, T004, T008, T009 | `test_caracteristicas.py`, `test_evaluacion_prediccion.py` |
| `FR-007` (Pérdida total MSE + PINN) | `entrenamiento.py` | T005, T007 | `test_modelo_entrenamiento.py` |
| `FR-008` (Early stopping por `val_mse`) | `entrenamiento.py` | T005, T007 | `test_modelo_entrenamiento.py` |
| `FR-009` (Reproducibilidad semilla 42) | `entrenamiento.py`, `cli.py` | T005, T007, T011, T012 | `test_modelo_entrenamiento.py`, `test_estimador_cli.py` |
| `FR-010` (Tiempo por época y hardware) | `entrenamiento.py` | T005, T007 | `test_modelo_entrenamiento.py`, `test_estimador_cli.py` |
| `FR-011` (Evaluación física y región `< 5`) | `evaluacion.py` | T008, T009 | `test_evaluacion_prediccion.py` |
| `FR-012` (Inferencia consultiva `cargar`) | `prediccion.py` | T008, T010 | `test_evaluacion_prediccion.py` |
| `FR-013` (CLI `entrenar-estimador-termico`) | `cli.py`, `pyproject.toml` | T001, T011, T012 | `test_estimador_cli.py` |
| `FR-014` (Suite TDD y 0 regresiones) | `tests/estimador_termico/` | T002–T014 | Suite global `pytest tests` |

**Cobertura**: 14 / 14 requisitos funcionales (`100 %`) y 5 / 5 criterios de éxito (`100 %`) trazados a tareas y pruebas concretas.

---

## 2. Riesgos Técnicos y Mitigaciones

| ID | Severidad | Riesgo | Mitigación diseñada |
|---|---|---|---|
| R1 | Media | Overflow en `torch.exp()` durante la evaluación de la penalización PINN en modo `log` en épocas tempranas. | Aplicar `torch.clamp(dnbr_log, max=DNBR_LOG_MAX)` (`12.0`, `exp(12) ≈ 162754`) antes de `exp()` en `perdida_pinn` e `invertir_objetivos`. |
| R2 | Baja | Colisión de nombres de archivos de prueba en `pytest tests` (como `test_cli.py`). | Usar nombres únicos con prefijo/descriptor del módulo: `test_caracteristicas.py`, `test_modelo_entrenamiento.py`, `test_evaluacion_prediccion.py`, `test_estimador_cli.py`, `test_estimador_real.py`. |
| R3 | Media | Modificación involuntaria de módulos ajenos en `src/`. | Todo el código nuevo se aísla en `src/estimador_termico/`; se verificará `git diff --stat main -- src/` antes del cierre. |
| R4 | Baja | Consola Windows (`cp1252`) con caracteres UTF-8 en reporte. | Reutilizar el patrón `_tolerar_consolas_limitadas()` en `cli.py`. |

**Conclusión del análisis**: 0 brechas bloqueantes, cobertura al 100 %. Plan aprobado para iniciar implementación TDD.
