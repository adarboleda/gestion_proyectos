# Implementation Plan: Explicaciones contrafácticas

**Branch**: `016-explicaciones-contrafacticas` | **Fecha**: 2026-12-14 | **Spec**: [spec.md](spec.md)

---

## 1. Technical Context & Approach

Se implementa el paquete `src/contrafacticos/` para responder **qué variables físicas tendrían que cambiar** (y en qué magnitud) para que el recomendador EOP de PWR 3L cambie el procedimiento recomendado (`mapeo_eop.mapeo.procedimiento` sobre la predicción de `clasificador_etapa1`), probando explícitamente **combinaciones de más de dos variables** (`k = 1, 2, ..., max_variables`, con `5` por defecto y hasta `26`):

1. **Perfiles sin fuga (`perfiles.py`)**: calcula el perfil medio `(30, 26)` por familia (`NORM`, `LOCA`, `TRANS`) exclusivamente sobre las ventanas de las corridas de entrenamiento listadas en `modelo.json` del clasificador de Etapa 1, verificando ausencia de fuga con `explicabilidad.referencia.verificar_modelo`.
2. **Motor contrafáctico (`motor.py`)**:
   - Toma una serie cruda hasta el instante actual `t` (causalidad estricta), construye la ventana escalada `(30, 26)` con `clasificador_etapa1.muestras.ventanas` y obtiene la recomendación con umbral `0.80` y el procedimiento EOP original (`mapeo_eop.mapeo.procedimiento`).
   - Ordena las familias objetivo candidatas cuyo procedimiento difiera del actual (priorizando procedimientos firmes distintos, y reservando el paso a abstención `INCIERTO` como respaldo).
   - Evalúa primero `k = 1` sobre las 26 variables y ordena los sensores según su sensibilidad individual (ganancia de probabilidad hacia la familia objetivo).
   - Para `k >= 2` (incluyendo **combinaciones de más de dos variables**: `k = 3, 4, 5, ...`), evalúa en lotes vectorizados en PyTorch todas las combinaciones de tamaño `k` entre las `top_m` candidatas más influyentes (más prefijos `top-k` si `k > top_m`) sobre los pasos `alpha = 0.1..1.0`.
   - Verifica el cambio real sobre la ventana perturbada, traduce cada desplazamiento a unidades físicas del catálogo (`explicabilidad.catalogo.sensor`) y redacta la narrativa en español.
3. **Evaluación sobre prueba (`evaluacion.py`)**: evalúa todos los instantes fijos de las corridas de prueba (`10 s` y `30 s` tras el inicio en eventos; `t = 60 s` en `NORM`), compara la cobertura de `k <= 2` frente a `k <= max_variables`, reporta el desglose por `k`, latencia (mediana/p95) y casos no resueltos.
4. **Reporte y CLI (`reporte.py`, `cli.py`)**: comando `explicar-contrafacticos` con publicación atómica de `contrafacticos.json`, `contrafacticos.txt` y `contrafacticos.csv`.
5. **Alcance estricto**: 0 cambios en paquetes existentes de `src/`.

### Constitution Check (Constitución v2.0.0)

| Principio | Estado | Justificación |
|---|---|---|
| I. IA estrictamente consultiva | CUMPLE | Todo resultado y reporte lleva aviso consultivo visible; si `atws=True` advierte que la regla determinista de ATWS prevalece y no se sustituye. |
| II. Cero fuga de datos y causalidad | CUMPLE | Perfiles de referencia calculados exclusivamente con `train` (validado con `verificar_modelo`); inferencia en `t` usa solo filas `<= t`. |
| III. Honestidad y reproducibilidad | CUMPLE | Evaluación determinista (`semilla=42`), reportando abstenciones y casos sin contrafactual sin forzar respuestas, comparando honestamente `k <= 2` vs `k > 2`. |
| IV. Procedencia de datos | CUMPLE | Opera solo sobre PWR 3L sin mezclar NPPAD ni modificar datos originales o modelos guardados. |
| V. Alcance acotado a LOCA y ATWS | CUMPLE | Limita recomendaciones a procedimientos PWR 3L y declara que no reemplaza cálculos ni lógica de protección. |

---

## 2. Architecture & File Structure

```text
src/contrafacticos/
├── __init__.py
├── __main__.py
├── config.py        # Parámetros por defecto, familias, instantes de prueba, avisos consultivos
├── perfiles.py      # Construcción de perfiles medios (30, 26) por familia desde train sin fuga
├── motor.py         # MotorContrafactico: ranking de sensibilidad, búsqueda k=1..max_variables, deltas físicos
├── evaluacion.py    # Evaluación en conjunto de prueba, comparación k<=2 vs k>2 y latencia
├── reporte.py       # Serialización atómica contrafacticos.json, contrafacticos.txt y contrafacticos.csv
└── cli.py           # CLI `explicar-contrafacticos` y códigos de salida 0/1/3

tests/contrafacticos/
├── conftest.py
├── test_perfiles.py
├── test_motor_contrafactico.py
├── test_contrafacticos_evaluacion.py
├── test_contrafacticos_cli.py
└── test_contrafacticos_real.py
```

---

## 3. Plan de Fases (TDD)

1. **Setup**: registrar `explicar-contrafacticos` en `pyproject.toml`, añadir `resultados_contrafacticos/` a `.gitignore`, crear `__init__.py`, `__main__.py`, `config.py`.
2. **Perfiles sin fuga (US3)**: pruebas en rojo y `perfiles.py`.
3. **Motor contrafáctico `k = 1..max_variables` (US1, US2)**: pruebas unitarias cubriendo `k=1`, `k=2`, **`k=3` y `k=4` (más de dos variables)**, abstención, no encontrado, causalidad, unidades físicas y ATWS; implementar `motor.py`.
4. **Evaluación, Reportes y CLI (US4)**: pruebas de comparación `k<=2` vs `k>2`, CSV/TXT/JSON y CLI `explicar-contrafacticos`; implementar `evaluacion.py`, `reporte.py` y `cli.py`.
5. **Validación Real PWR 3L y Cierre**: prueba de integración `test_contrafacticos_real.py`, ejecución real sobre PWR 3L, actualización de `README.md`, suite global y verificación de `git diff --stat main -- src/` vacío.
