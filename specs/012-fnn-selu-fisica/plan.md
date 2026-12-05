# Implementation Plan: Entrenar la FNN-SELU con penalización física

**Branch**: `012-fnn-selu-fisica` | **Fecha**: 2026-12-05 | **Spec**: [spec.md](spec.md)

---

## 1. Technical Context & Approach

Se implementa el estimador térmico consultivo (`src/estimador_termico/`) basado en una red **FNN-SELU** de 7 capas con inicialización **LeCun normal** y penalización física (**PINN loss**) para estimar simultáneamente **DNBR(t)** y **PCT(t)** (`TPCT`) segundo a segundo sobre el dominio **PWR 3L** (`preparacion_pwr3l`):

- **Entradas estrictamente causales (130 features)**: para cada corrida de 300 s con 26 variables medibles, se resta la línea base inicial `x[0]` y se calculan en cada instante `t` cuatro estadísticos acumulados sobre `[0..t]` (`mean`, `max`, `min`, `std`), sin utilizar datos futuros.
- **Transformación de objetivos (`--modo-dnbr`)**:
  - `log` (por defecto): transforma `DNBR` mediante `log(max(DNBR, 1e-6))` antes de estandarizar, ponderando proporcionalmente el error en plena potencia (`DNBR ≈ 2.29`) frente a la escala post-scram (`> 10000`) e imposibilitando predicciones negativas tras invertir `exp()`.
  - `acotado`: recorta `DNBR` a `[1.0, 5.0]` como región térmica relevante y recorta la salida física invertida a `[1.0, 5.0]`.
- **Penalización física (PINN loss)**: `L_total = MSE(pred_norm, target_norm) + lambda_pinn * L_pinn`, con `L_pinn = mean(relu(1.0 - dnbr_fis)) + 0.01 * mean(relu(100.0 - pct_fis))` calculada en unidades físicas reales desnormalizadas.
- **Telemetría de tiempos y hardware**: medición por época con `time.perf_counter()` (`duracion_s`, tiempos total/medio/mín/máx) y ficha de hardware (`dispositivo`, `cpu_nombre`, `nucleos_logicos`, `hilos_torch`, `so`, `python`, `torch`, `gpu`).
- **Alcance estricto**: paquete independiente en `src/estimador_termico/` y pruebas en `tests/estimador_termico/`, sin modificar otros paquetes de `src/`.

### Constitution Check (Constitución v2.0.0)

| Principio | Estado | Justificación |
|---|---|---|
| I. IA estrictamente consultiva | CUMPLE | Toda salida e informe declara explícitamente que el estimador solo aconseja al operador y no sustituye al simulador ni actúa sobre la planta. |
| II. Cero fuga de datos y causalidad | CUMPLE | Reparto reutilizado de `preparacion_pwr3l` por grupos pareados y gemelos ATWS; escaladores ajustados solo sobre `train`; características estrictamente causales `[0..t]`. |
| III. Honestidad y reproducibilidad | CUMPLE | Entrenamiento determinista con semilla 42; métricas reales reportadas por clase, conjunto y región crítica (`DNBR < 5.0`), incluidos errores negativos o violaciones si ocurren. |
| IV. Procedencia de datos | CUMPLE | Opera solo sobre PWR 3L en modo lectura sin mezclar NPPAD ni alterar el dataset original. |
| V. Alcance acotado a LOCA y ATWS | CUMPLE | Estima márgenes térmicos de los escenarios PWR 3L declarando explícitamente que no reemplaza el cálculo termohidráulico del simulador. |

---

## 2. Architecture & File Structure

```text
src/estimador_termico/
├── __init__.py
├── __main__.py
├── config.py             # Hiperparámetros, modos DNBR, pisos físicos, artefactos y aviso consultivo
├── caracteristicas.py    # 130 features causales, extracción y transformación log/acotado de objetivos, escalado
├── modelo.py             # FNNSELUTermica: 7 capas (6 ocultas SELU + AlphaDropout + LeCun normal + lineal)
├── entrenamiento.py      # detectar_hardware(), perdida_pinn(), entrenar() con tiempo por época y early stopping
├── evaluacion.py         # Métricas físicas, MAE región DNBR < 5, conteo de negativos, reporte JSON/TXT
├── prediccion.py         # EstimadorTermico y cargar(ruta) para inferencia consultiva en línea
└── cli.py                # Comando `entrenar-estimador-termico` con publicación atómica y códigos 0/1/3

tests/estimador_termico/
├── conftest.py
├── test_caracteristicas.py
├── test_modelo_entrenamiento.py
├── test_evaluacion_prediccion.py
├── test_estimador_cli.py
└── test_estimador_real.py
```

---

## 3. Fases de Ejecución (TDD)

1. **Setup**: registrar script `entrenar-estimador-termico` en `pyproject.toml`, crear estructura base y `config.py`.
2. **Características y Transformación de DNBR (US1)**: pruebas unitarias de causalidad de 130 features, transformación `log` / `acotado` sin valores negativos y escalado exclusivo de `train`.
3. **Arquitectura FNN-SELU, PINN Loss, Tiempos y Hardware (US2, US3)**: pruebas de inicialización LeCun, cálculo de gradiente PINN, determinismo, registro de `duracion_s` y ficha de `hardware`.
4. **Evaluación, Inferencia Consultiva y CLI (US4)**: pruebas de métricas físicas (región `DNBR < 5.0`, negativos = 0), `cargar()` + `estimar()` y publicación atómica del CLI.
5. **Validación Real PWR 3L, Documentación y Cierre**: corrida real con `PWR 3L`, actualización de `README.md`, suite completa `pytest tests -q` y verificación `git diff --stat main -- src/`.
