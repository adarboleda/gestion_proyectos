# Tasks: Consola del operador en español e inglés (KAN-35)

**Input**: Design documents from `specs/017-consola-operador-bilingue/`  
**Prerequisites**: `spec.md`, `plan.md`, `research.md`, `data-model.md`, `contracts/cli.md`, `contracts/salidas.md`  
**Tests**: `tests/consola_operador/test_traducciones.py`, `tests/consola_operador/test_datos_consola.py`, `tests/consola_operador/test_plantilla_html.py`, `tests/consola_operador/test_consola_cli.py`, `tests/consola_operador/test_consola_real.py`  
**Estado**: Completado

---

## Phase 1: Setup

- [x] T001 Actualizar `pyproject.toml` (añadir `construir-consola = "consola_operador.cli:main"`), añadir `resultados_consola/` a `.gitignore`, y crear `src/consola_operador/__init__.py`, `__main__.py` y `config.py`
- [x] T002 Crear `tests/consola_operador/conftest.py` con fixtures sintéticos completos (corridas PWR 3L, Etapa 1, Etapa 2 opcional y estimador térmico)

---

## Phase 2: User Story 4 - Diccionario Bilingüe ES / EN y Glosario Nuclear

- [x] T003 [P] [US4] Crear `tests/consola_operador/test_traducciones.py` verificando paridad 100 % de claves ES/EN, aviso consultivo bilingüe, descripciones EOP y glosario técnico nuclear
- [x] T004 [US4] Implementar `src/consola_operador/traducciones.py`: `TEXTOS`, `EOP_I18N`, `SENSORES_EN`, traducción de frases locales y contrafácticas en inglés y español

---

## Phase 3: User Story 1, 2 & 3 - Datos Sincronizados (Diagnóstico, EOP, Alertas, DNBR/PCT y Explicaciones)

- [x] T005 [P] [US1] [US2] [US3] Crear `tests/consola_operador/test_datos_consola.py` probando líneas de tiempo de diagnóstico, Etapa 2, EOP, alertas post-disparo, curvas DNBR/PCT y explicaciones locales y contrafácticas sin fuga
- [x] T006 [US1] [US2] [US3] Implementar `src/consola_operador/datos.py`: `construir_datos_consola` integrando todos los paquetes previos sin modificarlos

---

## Phase 4: Plantilla HTML Autosuficiente, SVG y CLI `construir-consola`

- [x] T007 [P] [US1] [US2] [US4] Crear `tests/consola_operador/test_plantilla_html.py` probando HTML autosuficiente, controles paso a paso, selector de idioma `ES/EN`, SVG DNBR/PCT, paneles de explicación y escape seguro de JSON
- [x] T008 [US1] [US2] [US4] Implementar `src/consola_operador/plantilla.py`: `renderizar_html` con CSS de sala de control, gráficos SVG dinámicos, reproductor temporal y cambio de idioma en vivo
- [x] T009 [P] [US4] Crear `tests/consola_operador/test_consola_cli.py` probando `construir-consola`, publicación atómica de `consola_operador.html` y `datos_consola.json`, determinismo y códigos 0/1/3
- [x] T010 [US4] Implementar `src/consola_operador/cli.py`: parser, pipeline, publicación atómica y códigos de salida

---

## Phase 5: Validación Real PWR 3L, Documentación y Cierre

- [x] T011 Crear `tests/consola_operador/test_consola_real.py` (con skip si faltan datos PWR 3L o modelos guardados)
- [x] T012 Ejecutar `construir-consola` sobre `PWR 3L` real (`modelos\etapa1`, `modelos\etapa2`, `modelos\estimador_termico`), verificando `consola_operador.html` y `datos_consola.json`
- [x] T013 Ejecutar `pytest tests/consola_operador -v` con `IANUCLEAR_DATOS` y verificar todas las pruebas en verde
- [x] T014 Actualizar `README.md`, ejecutar suite completa `pytest tests -q` confirmando 0 regresiones y verificar `git diff --stat main -- src/` vacío
