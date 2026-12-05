# Implementation Plan: Búsqueda del tamaño de la red FNN-SELU con validación cruzada (PWR 3L)

**Branch**: `012-busqueda-tamano-fnn` | **Date**: 2026-12-05 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/012-busqueda-tamano-fnn/spec.md`

## Summary

Un paquete nuevo, `busqueda_fnn`, con el comando `buscar-tamano-fnn`, elige el tamaño de la red FNN-SELU que estima el margen térmico (DNBR y PCT) en cada segundo:

1. **Datos y reparto** (`cli.py`): corridas usables de PWR 3L, reparto de 004 con la semilla 42 y su verificación.
2. **Particiones** (`particiones.py`): 5 particiones de las 78 corridas de entrenamiento y validación, con los grupos de 004 enteros y cada familia (NORM, LOCA, ATWS) repartida entre todas.
3. **Entradas y objetivos** (`caracteristicas.py`): 26 variables medibles relativas a su valor inicial más media, máximo, mínimo y desviación acumulados de [0, t] (130 entradas causales); objetivos DNBR acotado a [1, 5] y PCT en °C; máscara de la región de plena potencia (PWNT ≥ 98 % del inicial).
4. **Red** (`red.py`): FNN-SELU de ancho y profundidad dados (Linear + SELU por capa oculta, inicialización LeCun normal, salida lineal), escalado ajustado solo con las corridas de entrenamiento, Adam 3·10⁻⁴, lotes de 256, 20 épocas, MSE.
5. **Métricas y elección** (`metricas.py`): MAE, RMSE y R² por objetivo en plena potencia y global; error combinado normalizado; resumen entre particiones; regla de un error estándar; comparación pareada con la referencia de 10 neuronas × 6 capas.
6. **Búsqueda** (`busqueda.py`): 13 configuraciones × 5 particiones, luego entrenamiento final de la elegida y la referencia con las 78 corridas y evaluación única en las 13 de prueba.
7. **Salidas** (`reporte.py`): `busqueda.json`, `particiones.csv`, `resumen.csv`, `prueba.csv` y `reporte.txt`, publicados juntos, con el aviso consultivo.

## Technical Context

**Language/Version**: Python 3.11 o superior (entorno: 3.12 en `.venv`)

**Primary Dependencies**: `preparacion_pwr3l` (lectura, grupos, reparto y verificación de 002–004), `preparacion_datos.salida.publicar`; numpy; PyTorch del extra `modelo`. Sin dependencias nuevas.

**Storage**: lee la carpeta PWR 3L (solo lectura); escribe en `resultados_busqueda_fnn/` (configurable), fuera de git

**Testing**: pytest; unitarias con arreglos construidos a mano (entradas, máscara, métricas, regla de elección, particiones); integración con corridas sintéticas con potencia, DNBR y PCT y 1 época; prueba real omitida sin `IANUCLEAR_DATOS`

**Target Platform**: línea de órdenes en Windows 11, CPU

**Project Type**: biblioteca Python con interfaz de línea de órdenes

**Performance Goals**: búsqueda completa (65 entrenamientos de validación cruzada + 2 finales, ~19 000 filas cada uno) en menos de 30 minutos en CPU; estimado 3–8 minutos

**Constraints**: causal (entradas de cada segundo solo con datos hasta ese segundo); sin fuga (grupos enteros, escalado solo con entrenamiento, prueba una vez); determinista con semilla; sin NPPAD; mensajes en español

**Scale/Scope**: 91 corridas usables; 78 de entrenamiento y validación (16 grupos NORM, 11 LOCA, 18 ATWS) en 5 particiones; 13 de prueba; 300 segundos por corrida

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

Constitución v2.0.0.

| Principio / regla | Evaluación | Cómo se cumple |
|---|---|---|
| I. IA estrictamente consultiva | Cumple | El reporte y todos los archivos llevan el aviso: es un análisis para elegir el tamaño de un estimador consultivo, no una herramienta de operación. |
| II. Cero fuga de datos | Cumple | Grupos de 004 enteros en una partición; escalado ajustado en cada partición solo con su entrenamiento; entradas causales (acumulados de [0, t]); la prueba se usa una sola vez, tras la elección. Se verifica el reparto y la disjunción de cada partición. |
| III. Honestidad y reproducibilidad | Cumple | Cada métrica y la región con su definición exacta en el JSON; se informa la elección por error global, la comparación con la referencia aunque sea desfavorable, y las configuraciones fallidas; un comando, determinista. |
| IV. Procedencia de datos | Cumple | Solo PWR 3L, en lectura; NPPAD no se usa. |
| V. Alcance acotado a LOCA y ATWS | Cumple | Estima el margen térmico en las corridas de LOCA, ATWS/TRIP_OK y operación normal de PWR 3L. |
| Restricciones | Cumple | Python; `src/busqueda_fnn/`, `tests/busqueda/`; español. |
| Flujo de desarrollo | Cumple | Ciclo Spec Kit completo; pruebas primero; commits `test(012)`/`feat(012)`/`docs(012)`; sesiones de métricas por fase. |

**Resultado de la puerta**: sin violaciones.

## Project Structure

### Documentation (this feature)

```text
specs/012-busqueda-tamano-fnn/
├── plan.md, research.md, data-model.md, quickstart.md
├── contracts/
│   ├── cli.md           # comando buscar-tamano-fnn
│   └── salidas.md       # busqueda.json, particiones.csv, resumen.csv, prueba.csv, reporte.txt
├── checklists/requirements.md
└── tasks.md
```

### Source Code (repository root)

```text
pyproject.toml                         # CAMBIO: guion buscar-tamano-fnn
.gitignore                             # CAMBIO: resultados_busqueda_fnn/
src/busqueda_fnn/                      # NUEVO
├── __init__.py, __main__.py
├── config.py                          # cuadrícula, referencia, región, límites del DNBR, entrenamiento, aviso
├── caracteristicas.py                 # entradas causales, objetivos y máscara de plena potencia
├── particiones.py                     # 5 particiones por grupos y familia; verificación de disjunción
├── red.py                             # FNN-SELU, escalado, entrenamiento y predicción (PyTorch)
├── metricas.py                        # MAE/RMSE/R² por región, error combinado, resumen, elección, referencia
├── busqueda.py                        # validación cruzada de las 13 configuraciones y evaluación final
├── reporte.py                         # JSON, CSV y reporte de texto
└── cli.py                             # orquestación y publicación

tests/busqueda/                        # NUEVO
├── conftest.py, ayudas_busqueda.py    # corridas sintéticas con potencia, DNBR y PCT
├── unit/test_busqueda_caracteristicas.py
├── unit/test_busqueda_particiones.py
├── unit/test_busqueda_red.py
├── unit/test_busqueda_metricas.py
├── unit/test_busqueda_reporte.py
├── integration/test_busqueda_cli.py
└── integration/test_busqueda_real.py
```

**Structure Decision**: un paquete propio, separado de los clasificadores; solo lee lo que publica la preparación de 002–004. La red se aísla en `red.py` para que el resto (métricas, elección, reporte) se pruebe sin PyTorch.

## Complexity Tracking

Sin violaciones de la constitución que justificar.

## Re-evaluación tras el diseño (Fase 1)

[data-model.md](data-model.md) y [contracts/](contracts/) mantienen la puerta: `Particion` guarda los identificadores de entrenamiento y evaluación y se verifica su disjunción por corrida y por grupo; el `Escalador` se ajusta dentro de `entrenar()` con las corridas que recibe; la evaluación de prueba ocurre solo en `evaluar_final()`, después de `elegir()`. **Cumple**.
