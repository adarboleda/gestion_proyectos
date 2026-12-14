# Implementation Plan: Explicabilidad local con SHAP y respaldo por oclusión (PWR 3L)

**Branch**: `015-explicabilidad-shap` | **Date**: 2026-12-14 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/015-explicabilidad-shap/spec.md`

## Summary

Un paquete nuevo, `explicabilidad`, con el comando `explicar-diagnostico`, explica cada diagnóstico de la Etapa 1 (familia) y de la Etapa 2 (rama caliente o fría) con los sensores que lo justifican y una frase en unidades físicas:

1. **Catálogo** (`catalogo.py`): nombre, unidad y ruido documentado de las 26 variables medibles y de los canales PWR y PWNT de la Etapa 2.
2. **Referencia** (`referencia.py`): mediana de cada sensor en las corridas NORM de entrenamiento (las que figuran en el `modelo.json` guardado), escalada con el escalador guardado.
3. **Juego de atribución** (`juego.py`): cada sensor (o canal) es un jugador; el valor de una coalición es la probabilidad de la clase explicada cuando los sensores fuera de la coalición se reemplazan, en toda la ventana, por su referencia. Reutiliza los modelos y escaladores guardados de 005 y 009 sin reentrenar.
4. **Atribución** (`atribucion.py`): SHAP (KernelExplainer sobre ese juego, 26 jugadores en Etapa 1 y 2 en Etapa 2) y oclusión de un sensor a la vez; ambos devuelven aportes firmados en probabilidad.
5. **Frases** (`frases.py`): una frase por sensor con su cambio en la ventana, valor inicial y final y referencia normal, en unidades del catálogo.
6. **Explicador** (`explicador.py`): API `explicar_etapa1` y `explicar_etapa2`; usa SHAP y cae a oclusión (con el motivo) si SHAP no está instalado o falla.
7. **Evaluación** (`evaluacion.py`): sobre las corridas de prueba, frecuencia de sensores en el top-3, fidelidad frente al azar, acuerdo SHAP–oclusión y tiempos.
8. **Salidas** (`reporte.py`, `cli.py`): `explicaciones.csv`, `resumen_sensores.csv`, `fidelidad.csv`, `acuerdo.csv`, `explicabilidad.json`, `reporte.txt` y `tiempos.csv`, publicados juntos de forma atómica con el aviso consultivo.

## Technical Context

**Language/Version**: Python 3.11 o superior (entorno: 3.12 en `.venv`)

**Primary Dependencies**: `clasificador_etapa1` y `clasificador_etapa2` (modelos guardados, ventanas, canales), `preparacion_pwr3l` (lectura, grupos, reparto), `preparacion_datos.salida.publicar`; numpy; PyTorch del extra `modelo`; **`shap>=0.45` como extra opcional `explicabilidad`** (sin él, todo funciona por oclusión).

**Storage**: lee la carpeta PWR 3L (solo lectura) y `modelos/etapa1`, `modelos/etapa2` (solo lectura); escribe en `resultados_explicabilidad/` (configurable), fuera de git

**Testing**: pytest; unitarias con ventanas y modelos pequeños construidos a mano (catálogo, referencia, juego, aditividad, oclusión, frases, respaldo); integración con corridas sintéticas y 1 época; prueba real omitida sin `IANUCLEAR_DATOS`; pruebas con SHAP omitidas con `importorskip` si no está instalado

**Target Platform**: línea de órdenes en Windows 11, CPU

**Project Type**: biblioteca Python con interfaz de línea de órdenes

**Performance Goals**: explicación por SHAP en ~0,2 s (prototipo medido: 26 jugadores, 2048 coaliciones, Bi-LSTM de 32 unidades) y por oclusión en milisegundos; evaluación completa (≈ 100 diagnósticos × 2 métodos, más 20 sorteos de azar por diagnóstico) en menos de 10 minutos, sin contar la carga de datos

**Constraints**: causal (la explicación en el instante `t` usa solo filas hasta `t`); sin fuga (referencia solo de corridas de entrenamiento, modelos sin reentrenar, prueba solo para evaluar); determinista con semilla (tiempos aparte); sin NPPAD; mensajes en español

**Scale/Scope**: 13 corridas de prueba de 91 usables (reparto de 004, semilla 42); instantes +10 s y +30 s del evento (t = 60 s en NORM); Etapa 1 con 26 sensores, Etapa 2 con 2 canales

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

Constitución v2.0.0.

| Principio / regla | Evaluación | Cómo se cumple |
|---|---|---|
| I. IA estrictamente consultiva | Cumple | Cada explicación y cada reporte llevan el aviso consultivo y la aclaración de que los sensores explican la decisión del modelo, no la causa física; no actúa sobre la planta ni reemplaza la regla de ATWS. |
| II. Cero fuga de datos | Cumple | La referencia sale solo de las corridas NORM listadas como entrenamiento en el `modelo.json`; se verifica que ninguna corrida explicada esté en entrenamiento ni validación; modelos y escaladores guardados, sin reentrenar; la ventana en `t` usa filas ≤ `t`. |
| III. Honestidad y reproducibilidad | Cumple | Los resultados desfavorables (fidelidad no mejor que el azar, desacuerdo SHAP–oclusión, sensores sin sentido físico) se publican; un comando, determinista con semilla; los artefactos no se editan a mano. |
| IV. Procedencia de datos | Cumple | Solo PWR 3L, en lectura; las unidades salen de la documentación del dataset, no se inventan. |
| V. Alcance acotado a LOCA y ATWS | Cumple | Explica los diagnósticos de Etapa 1 y 2 ya existentes; no agrega accidentes. |
| Restricciones | Cumple | Python; `src/explicabilidad/`, `tests/explicabilidad/`; español. |
| Flujo de desarrollo | Cumple | Ciclo Spec Kit completo; pruebas primero; commits `test(015)`/`feat(015)`/`docs(015)`; sesiones de métricas por fase con el modelo registrado. |

**Resultado de la puerta**: sin violaciones. Tras el diseño (Fase 1) se vuelve a cumplir: el único añadido externo es `shap`, opcional.

## Project Structure

### Documentation (this feature)

```text
specs/015-explicabilidad-shap/
├── plan.md, research.md, data-model.md, quickstart.md
├── contracts/
│   ├── cli.md           # comando explicar-diagnostico y API de explicación
│   └── salidas.md       # explicaciones.csv, resumen_sensores.csv, fidelidad.csv, acuerdo.csv, explicabilidad.json, reporte.txt, tiempos.csv
├── checklists/requirements.md
└── tasks.md
```

### Source Code (repository root)

```text
src/explicabilidad/
├── __init__.py
├── __main__.py
├── config.py        # constantes: k, nsamples, umbrales, semilla, aviso, archivos
├── catalogo.py      # 26 sensores + PWR: nombre, unidad, ruido
├── referencia.py    # mediana NORM de entrenamiento, escalada
├── juego.py         # valor de coalición: probabilidad con sensores reemplazados
├── atribucion.py    # SHAP (Kernel) y oclusión; acuerdo entre métodos
├── frases.py        # frase por sensor en unidades físicas
├── explicador.py    # API con respaldo SHAP → oclusión
├── evaluacion.py    # instantes de prueba, frecuencias, fidelidad, acuerdo, tiempos
├── reporte.py       # tablas, JSON y texto
└── cli.py           # explicar-diagnostico

tests/explicabilidad/
├── ayudas_explicabilidad.py, conftest.py
├── unit/test_explicabilidad_{catalogo,referencia,juego,atribucion,frases,explicador,evaluacion,reporte}.py
└── integration/test_explicabilidad_{cli,real}.py
```

**Structure Decision**: un paquete nuevo e independiente, que importa los modelos y utilidades de 005, 009 y 002–004 sin modificarlos. `pyproject.toml` añade el extra `explicabilidad`, el comando y los paquetes.

## Complexity Tracking

Sin violaciones que justificar.
