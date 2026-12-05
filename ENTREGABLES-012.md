# Duodécima iteración SDD: `012-fnn-selu-fisica`

**Actividad**: «Entrenar la FNN-SELU con penalización física»  
**Rama**: `012-fnn-selu-fisica` (creada desde `main`) · **Fecha**: 2026-12-05  
**Herramienta**: GitHub Spec Kit + `speckit-metricas` (`antigravity` / `gemini-4-neon`, razonamiento `medium`) · **Constitución**: v2.0.0, sin cambios  

> **Estado: iteración completa y convergente (`converged`).**  
> Se ejecutaron todas las fases de Spec Kit (`/speckit-specify` → `/speckit-clarify` → `/speckit-plan` → `/speckit-tasks` → `/speckit-analyze` → `/speckit-implement` → `/speckit-converge`) y todos los scripts de métricas (`sesion`, `puntos`, `recolectar`, `calibrar`, `estimar`). Las 14 tareas (`T001`–`T014`, 51 puntos de tarea) y las 13 pruebas unitarias e integración en `tests/estimador_termico/` están en verde (suite global del repositorio: **451 pasadas, 20 omitidas, 0 fallos**).

---

## 1. Qué pide la tarea y alcance

> **Descripción**:  
> Entrenar el estimador de DNBR y PCT. Predecir log(DNBR) o un DNBR acotado, para que el error a plena potencia pese en el entrenamiento y no aparezcan valores negativos. Registrar tiempo por época y hardware.

- **Dominio exclusivo**: reactor **PWR 3L** (`preparacion_pwr3l`, 26 variables medibles en sala de control y objetivos `DNBR` y `TPCT` a `1 s` de paso), sin mezclar NPPAD (Principio IV de la Constitución) y **sin modificar ninguno de los paquetes existentes en `src/`** (`git diff --stat main -- src/` vacío).
- **Entradas causales (130 features)**: para cada instante `t`, las 26 variables relativas a `x[0]` más 4 estadísticos estrictamente causales (`mean`, `max`, `min`, `std` acumulados sobre `[0..t]`), sin información futura.
- **Representación no negativa de DNBR (`--modo-dnbr`)**:
  - `log` (por defecto): predice `log(DNBR)` normalizado; al invertir `exp()`, el error relativo a plena potencia (`DNBR ≈ 2.29`) pesa proporcionalmente frente a los valores post-scram (hasta `11503`) y es matemáticamente imposible obtener `DNBR <= 0`.
  - `acotado`: acota el objetivo `DNBR` al rango `[1.0, 5.0]` (región crítica de plena potencia) e invierte con recorte físico `[1.0, 5.0]`, sin valores negativos.
- **Penalización física (PINN loss)** + **Registro de tiempo por época y hardware**: `L_total = MSE + 0.1 * L_pinn`, midiendo `duracion_s` por época y persistiendo resumen de tiempos y ficha completa de hardware en `modelo.json` y `reporte.json`.

---

## 2. Decisiones técnicas clave

1. **Arquitectura `FNNSELUTermica`**: 7 capas lineales (`[256, 256, 128, 128, 64, 64]` ocultas con `nn.SELU()` + salida lineal de 2 neuronas para `[DNBR, PCT]`), inicializada con distribución **LeCun normal** ($\mathcal{N}(0, \sqrt{1/\text{fan\_in}})$) y sesgos en cero. `dropout = 0.0` y `lr = 3e-4` por defecto para evitar el sesgo en estado nominal observado con `AlphaDropout` en PWR 3L (configurable vía hiperparámetros).
2. **Penalización física en unidades físicas reales**:
   $$\mathcal{L}_{\text{pinn}} = \text{mean}(\text{ReLU}(1.0 - \widehat{\text{DNBR}}_{\text{fís}})) + 0.01 \cdot \text{mean}(\text{ReLU}(100.0 - \widehat{\text{PCT}}_{\text{fís}}))$$
   En modo `log`, se acota superiormente a `DNBR_LOG_MAX = 12.0` antes de aplicar `exp()` para estabilidad numérica. En modo `acotado`, la penalización se calcula antes del recorte final para mantener gradiente activo.
3. **Selección de checkpoint (`early stopping`)**: por `val_mse` puro en espacio normalizado (sin sumar `val_pinn`).
4. **Cero fuga de información**: reparto agrupado por severidad pareada y gemelos ATWS reutilizado de `preparacion_pwr3l` (`63` corridas en `train`, `15` en `val`, `13` en `test`) y escaladores `escalador_x` / `escalador_y` ajustados exclusivamente sobre `train`.

---

## 3. Fases completadas con GitHub Spec Kit

| # | Fase | Comando Spec Kit | Entregables |
|---|---|---|---|
| 1 | Especificar | `/speckit-specify` | [spec.md](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/specs/012-fnn-selu-fisica/spec.md), [requirements.md](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/specs/012-fnn-selu-fisica/checklists/requirements.md) (16/16 PASS) |
| 2 | Aclarar | `/speckit-clarify` | Sección `Clarifications` en `spec.md` (4 decisiones técnicas) |
| 3 | Planificar | `/speckit-plan` | [plan.md](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/specs/012-fnn-selu-fisica/plan.md), [research.md](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/specs/012-fnn-selu-fisica/research.md), [data-model.md](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/specs/012-fnn-selu-fisica/data-model.md), [cli.md](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/specs/012-fnn-selu-fisica/contracts/cli.md), [salidas.md](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/specs/012-fnn-selu-fisica/contracts/salidas.md), [quickstart.md](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/specs/012-fnn-selu-fisica/quickstart.md) |
| 4 | Tareas y Puntos | `/speckit-tasks` + `puntos.ps1` | [tasks.md](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/specs/012-fnn-selu-fisica/tasks.md) (`T001`–`T014`), [puntos-tarea.csv](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/specs/012-fnn-selu-fisica/puntos-tarea.csv) (**51 PTS**) |
| 5 | Analizar | `/speckit-analyze` | [analisis-inicial.md](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/specs/012-fnn-selu-fisica/analisis-inicial.md) (100 % cobertura, 0 hallazgos bloqueantes) |
| 6 | Implementar | `/speckit-implement` | `src/estimador_termico/`, `tests/estimador_termico/`, script `entrenar-estimador-termico` |
| 7 | Convergencia | `/speckit-converge` | [auditoria.md](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/specs/012-fnn-selu-fisica/auditoria.md) (**`converged`**, 14/14 tareas completadas) |

---

## 4. Qué se construyó

### Paquete `src/estimador_termico/`
- [`config.py`](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/src/estimador_termico/config.py): hiperparámetros, cotas físicas (`DNBR_ACOTADO=(1.0, 5.0)`, `DNBR_PISO_FISICO=1.0`, `PCT_PISO_FISICO=100.0`), arquitectura `[256, 256, 128, 128, 64, 64]` y aviso consultivo.
- [`caracteristicas.py`](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/src/estimador_termico/caracteristicas.py): `extraer_caracteristicas_causales` (`(T, 130)`), `extraer_objetivos`, `transformar_objetivos`, `invertir_objetivos`, `ajustar_escalador` y `aplicar_escalador`.
- [`modelo.py`](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/src/estimador_termico/modelo.py): `FNNSELUTermica` de 7 capas con `SELU`, `AlphaDropout` configurable e inicialización LeCun normal.
- [`entrenamiento.py`](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/src/estimador_termico/entrenamiento.py): `detectar_hardware`, `perdida_pinn`, `entrenar` (mide `duracion_s` por época con `time.perf_counter()` y guarda mejor checkpoint por `val_mse`), `predecir`.
- [`evaluacion.py`](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/src/estimador_termico/evaluacion.py): métricas físicas en validación/prueba (globales, región `DNBR < 5.0`, error en DNBR mínimo y PCT máxima por corrida, conteo de negativos, violaciones del piso físico, desglose por clase y reporte TXT/JSON).
- [`prediccion.py`](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/src/estimador_termico/prediccion.py): `EstimadorTermico` y `cargar(ruta)` para inferencia consultiva.
- [`cli.py`](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/src/estimador_termico/cli.py), [`__init__.py`](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/src/estimador_termico/__init__.py) y [`__main__.py`](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/src/estimador_termico/__main__.py): comando `entrenar-estimador-termico` con publicación atómica y códigos de salida `0`, `1` y `3`.

### Pruebas y Configuración
- [`tests/estimador_termico/conftest.py`](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/tests/estimador_termico/conftest.py)
- [`tests/estimador_termico/test_caracteristicas.py`](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/tests/estimador_termico/test_caracteristicas.py) (5 pruebas)
- [`tests/estimador_termico/test_modelo_entrenamiento.py`](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/tests/estimador_termico/test_modelo_entrenamiento.py) (3 pruebas)
- [`tests/estimador_termico/test_evaluacion_prediccion.py`](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/tests/estimador_termico/test_evaluacion_prediccion.py) (2 pruebas)
- [`tests/estimador_termico/test_estimador_cli.py`](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/tests/estimador_termico/test_estimador_cli.py) (2 pruebas)
- [`tests/estimador_termico/test_estimador_real.py`](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/tests/estimador_termico/test_estimador_real.py) (1 prueba de integración con PWR 3L real)
- [`pyproject.toml`](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/pyproject.toml) y [`README.md`](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/README.md)

---

## 5. Resultados con el dataset real (`PWR 3L`)

### 5.1 Hardware y Tiempos Registrados (`--modo-dnbr log`, 40 épocas, semilla 42)
- **Hardware**: `dispositivo = cpu` (`AMD64 Family 25 Model 117 Stepping 2, AuthenticAMD`), `nucleos_logicos = 12`, `hilos_torch = 6`, SO `Windows 11`, Python `3.12.15`, PyTorch `2.15.0+cpu`, GPU `None`.
- **Tiempos**: `40` épocas ejecutadas en **9.4688 s** (media **0.2367 s/época**, mín **0.1982 s**, máx **0.3069 s**). Mejor época: `38` (`val_mse = 0.022115`).
- **Reparto sin fuga**: `63` corridas en entrenamiento (`18 900` muestras), `15` en validación (`4 500` muestras), `13` en prueba (`3 900` muestras).

### 5.2 Métricas Físicas (`--modo-dnbr log`, por defecto)

| Conjunto | DNBR R² | DNBR MAE global | DNBR `< 5.0` MAE | Error DNBR mín medio | Negativos DNBR | Violaciones `< 1.0` | PCT MAE (°C) | PCT R² | Error PCT máx medio (°C) |
|---|---|---|---|---|---|---|---|---|---|
| **Validación** (15 corridas) | **0.9941** | 4.9537 | **0.5128** | 0.1820 | **0** | **0** | 5.2809 | **0.9936** | 3.0838 |
| **Prueba** (13 corridas) | **0.9771** | 52.7810 | **2.9761** | 0.0929 | **0** | **0** | 4.9734 | **0.9872** | 0.9379 |

Desglose destacado en **Prueba** en la región crítica `DNBR < 5.0`: `LOCA` MAE = **0.0530**, `LOCAC` MAE = **0.0800**, `NORM` MAE = **0.0444**, `TRIP_OK` MAE = **0.7089**, `ATWS` MAE = **21.1978**.

### 5.3 Verificación alternativa (`--modo-dnbr acotado [1.0, 5.0]`, 20 épocas)
- **Tiempo total**: **4.545 s** (media **0.227 s/época**).
- **Prueba**: DNBR `< 5.0` MAE = **0.0580**, error DNBR mín medio = **0.0195**, PCT MAE = **5.0712 °C** (R² = **0.9938**), **0 valores negativos**, **0 violaciones físicas (< 1.0)**.

---

## 6. Métricas registradas (`speckit-metricas`)

### 6.1 Sesiones de trabajo

| Sesión | Fase | Duración | Commits | Código | Pruebas |
|---|---|---|---|---|---|
| `20261205-1803-especificar-c57f.csv` | `especificar` | 0,25 h | 1 | +0 / −0 | +0 / −0 |
| `20261205-1803-aclarar-dcf4.csv` | `aclarar` | 0,25 h | 1 | +0 / −0 | +0 / −0 |
| `20261205-1804-planificar-50dd.csv` | `planificar` | 0,25 h | 1 | +0 / −0 | +0 / −0 |
| `20261205-1805-tareas-15d8.csv` | `tareas` | 0,25 h | 1 | +0 / −0 | +0 / −0 |
| `20261205-1806-analizar-e255.csv` | `analizar` | 0,25 h | 1 | +0 / −0 | +0 / −0 |
| `20261205-1807-implementar-b6da.csv` | `implementar` | 0,25 h | 1 | +1061 / −0 | +462 / −0 |

### 6.2 Consolidado (`recolectar.ps1`, `calibrar.ps1`, `estimar.ps1`)
- **Puntos de tarea (`012-fnn-selu-fisica`)**: **51 PTS** (14 tareas completadas al 100 %).
- **Líneas entregadas (`012`)**: +1061 líneas de código de producción, +462 líneas de pruebas, **0 líneas de desperdicio**.
- **Estimación calibrada para 51 PTS**: `0.011 PM` (~1.7 h, rango `1.4 – 1.9 h`).
- **Suite de pruebas**: `13/13` pasando en `tests/estimador_termico/` (con `IANUCLEAR_DATOS`) y **451 pasadas, 20 omitidas, 0 fallos** en la suite global `pytest tests -q`.

---

## 7. Estado Git y Siguientes Pasos

- **Rama actual**: `012-fnn-selu-fisica`.
- **Compromiso**: conforme a tu instrucción (*"y luego te doy luz verde para hacer push de la rama y despues merge a main"*), **NO** se ha ejecutado `git push` ni `git merge main`.
- Todo queda confirmado localmente en `012-fnn-selu-fisica` esperando tu revisión y luz verde.
