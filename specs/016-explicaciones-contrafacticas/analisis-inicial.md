# Análisis Inicial de Cobertura y Riesgos: `016-explicaciones-contrafacticas`

**Fecha**: 2026-12-14 · **Rama**: `016-explicaciones-contrafacticas`  
**Artefactos revisados**: `spec.md`, `plan.md`, `research.md`, `data-model.md`, `contracts/`, `tasks.md`

---

## 1. Matriz de Cobertura Requisitos ↔ Plan ↔ Tareas

| Requisito | Módulo objetivo | Tareas | Pruebas asignadas |
|---|---|---|---|
| `FR-001` (PWR 3L + Etapa 1 + `mapeo_eop` sin modificar `src/` ajeno) | `config.py`, `motor.py`, `cli.py` | T001, T006, T011, T014 | `test_motor_contrafactico.py`, `test_contrafacticos_cli.py`, `git diff` |
| `FR-002` (Perfiles `(30, 26)` solo de `train` + `verificar_modelo`) | `perfiles.py` | T003, T004 | `test_perfiles.py` |
| `FR-003` (Variables + deltas físicos hacia otro procedimiento) | `motor.py` | T005, T006 | `test_motor_contrafactico.py` |
| `FR-004` (Prioridad `cambio_procedimiento`, respaldo `abstencion`) | `motor.py` | T005, T006 | `test_motor_contrafactico.py` |
| `FR-005` (Combinaciones `k = 1..max_variables`, soporte `k > 2`) | `motor.py` | T005, T006 | `test_motor_contrafactico.py` |
| `FR-006` (Ranking por sensibilidad, `top_m` y pasos `alpha`) | `motor.py` | T005, T006 | `test_motor_contrafactico.py` |
| `FR-007` (Re-evaluación verificada de ventana perturbada) | `motor.py` | T005, T006 | `test_motor_contrafactico.py` |
| `FR-008` (Causalidad estricta `<= instante`) | `motor.py` | T005, T006 | `test_motor_contrafactico.py` |
| `FR-009` (Narrativa en español con catálogo y nota ATWS) | `motor.py` | T005, T006 | `test_motor_contrafactico.py` |
| `FR-010` (Evaluación en prueba, instantes fijos, `k<=2` vs `k>2`) | `evaluacion.py`, `reporte.py` | T007, T008, T009 | `test_contrafacticos_evaluacion.py` |
| `FR-011` (Latencia mediana/p95 y reporte honesto sin hallazgo) | `evaluacion.py`, `reporte.py` | T007, T008, T009 | `test_contrafacticos_evaluacion.py` |
| `FR-012` (Aviso consultivo obligatorio Principio I) | `config.py`, `motor.py`, `reporte.py` | T001, T006, T009 | `test_motor_contrafactico.py`, `test_contrafacticos_evaluacion.py` |
| `FR-013` (CLI `explicar-contrafacticos` atómico y códigos 0/1/3) | `cli.py`, `pyproject.toml` | T001, T010, T011 | `test_contrafacticos_cli.py` |
| `FR-014` (Suite TDD y 0 regresiones globales) | `tests/contrafacticos/` | T002–T014 | Suite global `pytest tests -q` |

**Cobertura**: 14 / 14 requisitos funcionales (`100 %`) y 5 / 5 criterios de éxito (`100 %`).

---

## 2. Riesgos Técnicos y Mitigaciones

| ID | Severidad | Riesgo | Mitigación diseñada |
|---|---|---|---|
| R1 | Media | Costo combinatorio si `max_variables` sube (p. ej. `k = 5..26` sobre 26 sensores). | Para `k = 2..top_m` (`top_m=6`) se enumeran combinaciones sobre las `top_m` variables de mayor sensibilidad individual; para `k > top_m` se evalúa el prefijo ordenado de las `k` variables top-sensibilidad. Todas las fracciones `alpha` de cada combinación (o bloque de combinaciones) se evalúan en batch PyTorch sin bucles Python por `alpha`. |
| R2 | Media | Inconsistencia si `clasificador_etapa1` de `modelos/etapa1` no existe localmente al iniciar T013. | Ejecutar `.venv\Scripts\entrenar-etapa1.exe --origen ... --salida modelos\etapa1` (regenerable deterministamente según `005` y gitignored). |
| R3 | Baja | Posible confusión de procedimientos cuando `LOCA` y `LOCAC` están en Etapa 1 vs Etapa 2. | En `mapeo_eop.mapeo.procedimiento`, Etapa 1 entrega familia (`NORM`, `LOCA`, `TRANS`, `INCIERTO`), que determina directamente la guía (`[]`, `["E-1", "ES-1.2"]`, `["E-0"]`/`["FR-S.1"]`, `revisión humana`). |
| R4 | Baja | Colisión de módulos `test_*.py` en pytest o modificación de paquetes previos en `src/`. | Nombres únicos (`test_perfiles.py`, `test_motor_contrafactico.py`, `test_contrafacticos_evaluacion.py`, `test_contrafacticos_cli.py`, `test_contrafacticos_real.py`) y verificación `git diff --stat main -- src/`. |

**Conclusión del análisis**: 0 hallazgos bloqueantes, plan listo para implementación TDD.
