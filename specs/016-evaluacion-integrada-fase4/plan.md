# Implementation Plan: Evaluación integrada de la Fase 4 y documentación (PWR 3L)

**Branch**: `016-evaluacion-integrada-fase4` | **Date**: 2026-12-14 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/016-evaluacion-integrada-fase4/spec.md`

## Summary

Un paquete nuevo, `evaluacion_fase4`, con el comando `evaluar-fase4`, orquesta las piezas ya existentes de la Fase 4 sobre las 13 corridas de prueba y publica lo que el asistente recomienda y por qué, junto con una evaluación honesta frente a la clase real. No entrena ni modifica nada:

1. **Componentes** (`componentes.py`): carga los modelos guardados (Etapa 1, Etapa 2, estimador térmico), reconstruye el reparto sin fuga (004), verifica que ninguna corrida de prueba figure en entrenamiento o validación de ningún modelo, calibra la regla de ATWS solo con entrenamiento y calcula el instante de la falla y el inicio del evento.
2. **Línea de tiempo** (`linea_tiempo.py`): para cada corrida de prueba y cada segundo, de forma causal, arma la recomendación integrada: familia de la Etapa 1 y su confianza, rama de la Etapa 2 (solo si la familia es LOCA), estado de la regla de ATWS emitido hasta ese segundo, procedimiento de la tabla fija de 014, y alertas térmicas desde la demanda, con la estimación y con las curvas reales del simulador.
3. **Explicaciones** (`explicaciones.py`): en los instantes fijos de 015 (+10 s, +30 s, t = 60 s en NORM) calcula la explicación del diagnóstico del asistente con `explicar_etapa1` y `explicar_etapa2` de 015 (SHAP con respaldo por oclusión).
4. **Resumen** (`resumen.py`): indicadores por familia real antes y después de la falla (correcto / abstención / error con confianza alta), coincidencia de procedimiento, regla de ATWS, contraste de alertas con las curvas reales, y las tres metas heredadas de 008 y 009 como cumplidas o no.
5. **Salidas** (`reporte.py`, `cli.py`): ocho archivos publicados juntos de forma atómica con el aviso consultivo y las limitaciones.
6. **Documentación**: sección del README y entregable `ENTREGABLES-016-evaluacion-integrada-fase4.md` con resultados, limitaciones y métricas de la iteración.

## Technical Context

**Language/Version**: Python 3.11 o superior (entorno: 3.12 en `.venv`)

**Primary Dependencies**: `clasificador_etapa1`, `clasificador_etapa2`, `estimador_termico` (modelos guardados), `regla_atws` (calibración y decisión), `tiempo_deteccion` (línea de tiempo, instante de la falla y metas de 008), `mapeo_eop` (tabla de procedimientos y alertas), `explicabilidad` (explicadores y referencias de 015), `preparacion_pwr3l` (lectura, grupos, reparto), `preparacion_datos.salida.publicar`; numpy; PyTorch del extra `modelo`; `shap` opcional (extra `explicabilidad`)

**Storage**: lee la carpeta PWR 3L (solo lectura) y `modelos/etapa1`, `modelos/etapa2`, `modelos/estimador_termico` (solo lectura); escribe en `resultados_evaluacion_fase4/` (configurable), fuera de git

**Testing**: pytest; unitarias con clasificadores sintéticos de 015 y un estimador falso por duck typing; integración con corridas y modelos sintéticos guardados; prueba real omitida sin `IANUCLEAR_DATOS` o sin los modelos; pruebas con SHAP con `importorskip`

**Target Platform**: línea de órdenes en Windows 11, CPU

**Project Type**: biblioteca Python con interfaz de línea de órdenes

**Performance Goals**: evaluación completa (13 corridas × 300 s, Etapa 2 segundo a segundo en las corridas LOCA, estimador una vez por corrida, ~30 explicaciones) en menos de 10 minutos; se espera cerca de 1 minuto (008 tarda ≈ 1 min y 015 ≈ 23 s)

**Constraints**: causal (cada segundo usa solo datos hasta ese segundo, incluida la regla de ATWS); sin fuga (modelos y referencias solo de entrenamiento; regla calibrada solo con entrenamiento; prueba solo para evaluar); determinista con semilla (tiempos aparte); sin NPPAD; mensajes en español; no modifica los paquetes existentes

**Scale/Scope**: 13 corridas de prueba × 300 s = 3 900 filas de línea de tiempo; unas 23 explicaciones de la Etapa 1 y las de la Etapa 2 que apliquen; 5 clases reales (NORM, LOCA, LOCAC, TRIP_OK, ATWS)

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

Constitución v2.0.0.

| Principio / regla | Evaluación | Cómo se cumple |
|---|---|---|
| I. IA estrictamente consultiva | Cumple | Toda salida (línea de tiempo, explicaciones, reporte, README, entregable) lleva el aviso consultivo; la decisión de la regla de ATWS se registra sin modificarla y no se sustituye. |
| II. Cero fuga de datos | Cumple | Se verifica que ninguna corrida de prueba figure en entrenamiento o validación de los tres modelos; la regla se calibra solo con entrenamiento; las referencias de las explicaciones salen de NORM de entrenamiento; cada segundo `t` usa solo datos ≤ `t` (incluida la decisión de ATWS). Las curvas reales del simulador se usan solo para contrastar alertas, nunca para recomendar. |
| III. Honestidad y reproducibilidad | Cumple | Resultados y metas no cumplidas se publican con el mismo detalle; un comando; determinista con semilla; los archivos no se editan a mano; las cifras del README y del entregable salen del reporte. |
| IV. Procedencia de datos | Cumple | Solo PWR 3L, en lectura; nada de NPPAD. |
| V. Alcance acotado a LOCA y ATWS | Cumple | Integra y mide las piezas existentes; no agrega accidentes; las estimaciones térmicas no se presentan como cálculo del simulador. |
| Restricciones | Cumple | Python; `src/evaluacion_fase4/`, `tests/evaluacion_fase4/`; español. |
| Flujo de desarrollo | Cumple | Ciclo Spec Kit completo; pruebas primero; commits `test(016)`/`feat(016)`/`docs(016)` con `Causa:` cuando se reescriba código; sesiones de métricas por fase con el modelo registrado. |

**Resultado de la puerta**: sin violaciones. Tras el diseño (Fase 1) se vuelve a cumplir: no hay dependencias nuevas.

## Project Structure

### Documentation (this feature)

```text
specs/016-evaluacion-integrada-fase4/
├── plan.md              # Este archivo
├── research.md          # Fase 0: decisiones
├── data-model.md        # Fase 1: registros e indicadores
├── quickstart.md        # Fase 1: cómo ejecutar y validar
├── contracts/
│   ├── cli.md           # comando evaluar-fase4
│   └── salidas.md       # archivos publicados
├── checklists/requirements.md
└── tasks.md             # Fase 2 (/speckit-tasks)
```

### Source Code (repository root)

```text
src/evaluacion_fase4/
├── __init__.py
├── __main__.py          # python -m evaluacion_fase4
├── config.py            # constantes, nombres de archivos, avisos, límites de las metas
├── componentes.py       # carga de modelos, reparto, verificación de fuga, regla y fallas
├── linea_tiempo.py      # recomendación integrada segundo a segundo (causal)
├── explicaciones.py     # explicación en los instantes fijos (015)
├── resumen.py           # indicadores, metas, contraste de alertas
├── reporte.py           # serialización de los ocho archivos y reporte de texto
└── cli.py               # evaluar-fase4

tests/evaluacion_fase4/
├── conftest.py
├── ayudas_fase4.py      # corridas, estimador falso y modelos sintéticos
├── unit/
│   ├── test_fase4_componentes.py
│   ├── test_fase4_linea_tiempo.py
│   ├── test_fase4_explicaciones.py
│   ├── test_fase4_resumen.py
│   └── test_fase4_reporte.py
└── integration/
    ├── test_fase4_cli.py
    └── test_fase4_real.py

pyproject.toml           # script evaluar-fase4 y descripción
README.md                # sección «Evaluación integrada de la Fase 4 (funcionalidad 016)»
ENTREGABLES-016-evaluacion-integrada-fase4.md       # entregable de la iteración
```

**Structure Decision**: un paquete nuevo en `src/` que solo importa de los existentes; ninguno se modifica (`git diff --stat 015 -- src/` solo muestra `evaluacion_fase4/`). Las ayudas de prueba de 015 (`tests/explicabilidad/ayudas_explicabilidad.py`) se reutilizan para los clasificadores sintéticos.

## Complexity Tracking

Sin violaciones de la constitución que justificar.
