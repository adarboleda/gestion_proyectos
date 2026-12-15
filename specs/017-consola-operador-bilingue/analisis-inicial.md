# Análisis Inicial de Cobertura y Riesgos: `017-consola-operador-bilingue` (KAN-35)

**Fecha**: 2026-12-14 · **Rama**: `017-consola-operador-bilingue`  
**Artefactos revisados**: `spec.md`, `plan.md`, `research.md`, `data-model.md`, `contracts/`, `tasks.md`

---

## 1. Matriz de Cobertura Requisitos ↔ Plan ↔ Tareas

| Requisito | Módulo objetivo | Tareas | Pruebas asignadas |
|---|---|---|---|
| `FR-001` (HTML autosuficiente + JSON) | `plantilla.py`, `cli.py` | T007–T010 | `test_plantilla_html.py`, `test_consola_cli.py` |
| `FR-002` (Diagnóstico Etapa 1/2 y ATWS en `t`) | `datos.py`, `plantilla.py` | T005–T008 | `test_datos_consola.py`, `test_plantilla_html.py` |
| `FR-003` (Procedimiento EOP y aviso propuesto) | `datos.py`, `traducciones.py`, `plantilla.py` | T003–T008 | `test_traducciones.py`, `test_datos_consola.py` |
| `FR-004` (Alertas térmicas post-disparo) | `datos.py`, `plantilla.py` | T005–T008 | `test_datos_consola.py`, `test_plantilla_html.py` |
| `FR-005` (Curvas SVG DNBR y PCT sincronizadas) | `datos.py`, `plantilla.py` | T005–T008 | `test_datos_consola.py`, `test_plantilla_html.py` |
| `FR-006` (Panel explicación local con respaldo oclusión) | `datos.py`, `traducciones.py`, `plantilla.py` | T003–T008 | `test_datos_consola.py`, `test_plantilla_html.py` |
| `FR-007` (Panel contrafáctico hasta `k > 2`) | `datos.py`, `traducciones.py`, `plantilla.py` | T003–T008 | `test_datos_consola.py`, `test_plantilla_html.py` |
| `FR-008` (Controles paso a paso y scrubber) | `plantilla.py` | T007, T008 | `test_plantilla_html.py` |
| `FR-009` (Selector ES/EN y glosario nuclear) | `traducciones.py`, `plantilla.py` | T003, T004, T007, T008 | `test_traducciones.py`, `test_plantilla_html.py` |
| `FR-010` (Banner consultivo permanente ES/EN) | `config.py`, `traducciones.py`, `plantilla.py` | T001, T003, T004, T008 | `test_traducciones.py`, `test_plantilla_html.py` |
| `FR-011` (Solo corridas de prueba, `verificar_modelo`) | `datos.py` | T005, T006 | `test_datos_consola.py` |
| `FR-012` (CLI `construir-consola` atómico 0/1/3) | `cli.py`, `pyproject.toml` | T001, T009, T010 | `test_consola_cli.py` |
| `FR-013` (Determinismo en `datos_consola.json`) | `datos.py`, `cli.py` | T006, T009, T010 | `test_consola_cli.py` |
| `FR-014` (Suite TDD y 0 cambios en `src/` ajeno) | `tests/consola_operador/` | T002–T014 | `pytest tests -q`, `git diff --stat main -- src/` |

**Cobertura**: 14 / 14 requisitos funcionales (`100 %`) y 5 / 5 criterios de éxito (`100 %`).

---

## 2. Riesgos Técnicos y Mitigaciones

| ID | Severidad | Riesgo | Mitigación diseñada |
|---|---|---|---|
| R1 | Media | Ruptura del HTML/JS si el JSON incrustado contiene `</script>`. | Escapar `</` → `<\/` dentro de `renderizar_html` al serializar JSON en `<script id="console-data">`. |
| R2 | Media | Tiempo excesivo al calcular explicaciones SHAP para todas las corridas si `shap` tarda demasiado. | Usar oclusión determinista rápida por defecto y ofrecer `--con-shap` opcional con fallback automático por oclusión. |
| R3 | Baja | Faltan claves de traducción en inglés o español en el selector `ES/EN`. | Prueba automatizada en `test_traducciones.py` que exige `set(TEXTOS["es"].keys()) == set(TEXTOS["en"].keys())` y paridad en `EOP_I18N` y `SENSORES_EN`. |
| R4 | Baja | Tamaño excesivo del HTML generado. | Redondear las series temporales a 2–4 decimales y embeber `P`, `LVPZ`, `PWNT` como señales clave de contexto junto a DNBR y PCT. |

**Conclusión del análisis**: 0 hallazgos bloqueantes, cobertura al 100 %. Plan aprobado para implementación TDD.
