# Decimosexta iteración SDD: `016-explicaciones-contrafacticas`

**Actividad**: «Explicaciones contrafácticas»  
**Rama**: `016-explicaciones-contrafacticas` (creada desde `main`) · **Fecha**: 2026-12-14  
**Herramienta**: GitHub Spec Kit + `speckit-metricas` (`antigravity` / `gemini-4-neon`, razonamiento `high`) · **Constitución**: v2.0.0, sin cambios  

> **Estado: iteración completa y convergente (`converged`).**  
> Se ejecutaron todas las fases de Spec Kit (`/speckit-specify` → `/speckit-clarify` → `/speckit-plan` → `/speckit-tasks` → `/speckit-analyze` → `/speckit-implement` → `/speckit-converge`) y todos los comandos de métricas (`sesion`, `puntos`, `recolectar`, `calibrar`, `estimar`). Las 14 tareas (`T001`–`T014`, 48 puntos de tarea) y las 9 pruebas de `tests/contrafacticos/` están en verde (suite global del repositorio: **634 pasadas, 37 omitidas, 0 fallos**).

---

## 1. Qué pide la tarea y alcance

> **Descripción**:  
> Responder qué variables tendrían que cambiar para que el sistema recomiende otro procedimiento. Probar también combinaciones de más de dos variables.

- **Orientación a procedimiento EOP**: evalúa la recomendación con umbral `0.80` del clasificador de Etapa 1 (`clasificador_etapa1`) y la mapea con `mapeo_eop.mapeo.procedimiento` (`NORM → []`, `LOCA → ["E-1", "ES-1.2"]`, `TRANS (sin ATWS) → ["E-0"]`, `TRANS (ATWS) → ["FR-S.1"]`, `INCIERTO → revisión humana`).
- **Combinaciones de más de dos variables (`k = 1..max_variables`)**: busca progresivamente por cardinalidad creciente (`max_variables = 5` por defecto, configurable hasta `26`), superando el límite clásico `k <= 2` (`xai_counterfactual.py` de `IA-Nuclear`) y cuantificando la ganancia adicional lograda con `k >= 3`.
- **Aislamiento estricto**: paquete propio en `src/contrafacticos/` y pruebas en `tests/contrafacticos/`, con **0 archivos modificados** en otros paquetes de `src/` (`git diff --stat main -- src/` vacío).

---

## 2. Algoritmo y garantías de seguridad

1. **Perfiles sin fuga (`perfiles.py`)**: calcula el perfil medio `(30, 26)` de cada familia (`NORM`, `LOCA`, `TRANS`) exclusivamente con las corridas listadas en `corridas["train"]` de `modelo.json`, validando ausencia de fuga con `explicabilidad.referencia.verificar_modelo`.
2. **Causalidad estricta y verificación (`motor.py`)**:
   - Recorta la serie en `[:instante + 1]` para usar exclusivamente información pasada y presente.
   - Ordena las 26 variables por sensibilidad individual (`alpha = 1.0`) hacia cada familia objetivo cuyo procedimiento EOP difiera del actual.
   - Evalúa por cardinalidad creciente `k = 1..max_variables`: para `k = 1` las 26 variables; para `k = 2..top_candidatas_combo` (`6`) todas las combinaciones (`C(6,2)=15`, `C(6,3)=20`, `C(6,4)=15`, `C(6,5)=6`) sobre lotes vectorizados de `alpha = 0.1..1.0` en PyTorch; y para `k > 6` prefijos ordenados `top-k`.
   - Prioriza cambios firmes a otro procedimiento (`tipo_cambio = "cambio_procedimiento"`), usando la abstención (`INCIERTO`, `tipo_cambio = "abstencion"`) solo como respaldo honesto cuando ninguna combinación hasta `k máx` alcanza confianza $\ge 0.80$ en otra clase.
   - Verifica explícitamente cada solución re-evaluando la ventana perturbada y traduce los deltas a unidades físicas del catálogo (`explicabilidad.catalogo.sensor`).
   - Cuando `atws=True` (regla determinista 006 → `FR-S.1`), añade la aclaración explícita de que el contrafactual neural no reemplaza la regla determinista de ATWS.

---

## 3. Fases completadas con GitHub Spec Kit

| # | Fase | Comando Spec Kit | Entregables |
|---|---|---|---|
| 1 | Especificar | `/speckit-specify` | [spec.md](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/specs/016-explicaciones-contrafacticas/spec.md), [requirements.md](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/specs/016-explicaciones-contrafacticas/checklists/requirements.md) (16/16 PASS) |
| 2 | Aclarar | `/speckit-clarify` | Sección `Clarifications` en `spec.md` (4 aclaraciones técnicas) |
| 3 | Planificar | `/speckit-plan` | [plan.md](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/specs/016-explicaciones-contrafacticas/plan.md), [research.md](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/specs/016-explicaciones-contrafacticas/research.md), [data-model.md](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/specs/016-explicaciones-contrafacticas/data-model.md), [cli.md](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/specs/016-explicaciones-contrafacticas/contracts/cli.md), [salidas.md](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/specs/016-explicaciones-contrafacticas/contracts/salidas.md), [quickstart.md](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/specs/016-explicaciones-contrafacticas/quickstart.md) |
| 4 | Tareas y Puntos | `/speckit-tasks` + `puntos.ps1` | [tasks.md](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/specs/016-explicaciones-contrafacticas/tasks.md) (`T001`–`T014`), [puntos-tarea.csv](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/specs/016-explicaciones-contrafacticas/puntos-tarea.csv) (**48 PTS**) |
| 5 | Analizar | `/speckit-analyze` | [analisis-inicial.md](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/specs/016-explicaciones-contrafacticas/analisis-inicial.md) (100 % cobertura, 0 brechas) |
| 6 | Implementar | `/speckit-implement` | `src/contrafacticos/`, `tests/contrafacticos/`, script `explicar-contrafacticos` |
| 7 | Convergencia | `/speckit-converge` | [auditoria.md](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/specs/016-explicaciones-contrafacticas/auditoria.md) (**`converged`**, 14/14 tareas completadas) |

---

## 4. Qué se construyó

### Paquete `src/contrafacticos/`
- [`config.py`](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/src/contrafacticos/config.py): constantes (`max_variables=5`, `alpha_step=0.10`, `top_candidatas_combo=6`, instantes de prueba y avisos consultivos).
- [`perfiles.py`](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/src/contrafacticos/perfiles.py): `PerfilesClase` y `construir_perfiles(...)` exclusivamente desde `train` con verificación de no fuga.
- [`motor.py`](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/src/contrafacticos/motor.py): `MotorContrafactico` con ranking de sensibilidad, combinaciones progresivas `k = 1..max_variables`, deltas físicos en unidades del catálogo y verificación explícita.
- [`evaluacion.py`](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/src/contrafacticos/evaluacion.py): `evaluar_prueba(...)` sobre instantes fijos de `test`, comparando `k <= 2` vs `k <= max_variables` y midiendo latencias.
- [`reporte.py`](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/src/contrafacticos/reporte.py): serialización de `contrafacticos.json`, `contrafacticos.txt` y `contrafacticos.csv`.
- [`cli.py`](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/src/contrafacticos/cli.py), [`__init__.py`](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/src/contrafacticos/__init__.py) y [`__main__.py`](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/src/contrafacticos/__main__.py): comando `explicar-contrafacticos` con publicación atómica y códigos de salida `0`, `1` y `3`.

### Pruebas y Configuración
- [`tests/contrafacticos/conftest.py`](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/tests/contrafacticos/conftest.py)
- [`tests/contrafacticos/test_perfiles.py`](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/tests/contrafacticos/test_perfiles.py) (2 pruebas)
- [`tests/contrafacticos/test_motor_contrafactico.py`](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/tests/contrafacticos/test_motor_contrafactico.py) (3 pruebas, incluyendo verificación exacta de `k = 3 > 2` variables)
- [`tests/contrafacticos/test_contrafacticos_evaluacion.py`](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/tests/contrafacticos/test_contrafacticos_evaluacion.py) (1 prueba)
- [`tests/contrafacticos/test_contrafacticos_cli.py`](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/tests/contrafacticos/test_contrafacticos_cli.py) (2 pruebas)
- [`tests/contrafacticos/test_contrafacticos_real.py`](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/tests/contrafacticos/test_contrafacticos_real.py) (1 prueba de integración con PWR 3L real)
- [`pyproject.toml`](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/pyproject.toml), [`.gitignore`](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/.gitignore) y [`README.md`](file:///C:/Users/Administrador/Desktop/gestion/gestion_proyectos/README.md)

---

## 5. Resultados con el dataset real (`PWR 3L`)

Ejecución de `.venv\Scripts\explicar-contrafacticos.exe --origen "C:\Users\Administrador\Desktop\Nuecleare\IA-Nuclear\PWR 3L" --etapa1 modelos\etapa1 --salida resultados_contrafacticos --max-variables 5`:

| Métrica | Resultado |
|---|---|
| Instantes evaluados en prueba | **23** (`10` eventos × 2 instantes `+10 s`, `+30 s` + `3` `NORM` en `t = 60 s`) |
| Contrafácticos encontrados (total) | **23 / 23 (100,0 %)** — `22` cambios firmes de procedimiento + `1` paso a abstención |
| Cobertura con hasta 2 variables (`k <= 2`) | **78,3 %** (`18/23`, `17` cambios firmes) |
| Cobertura con más de 2 variables (`k <= 5`) | **100,0 %** (`23/23`, `22` cambios firmes) |
| Ganancia por probar `k > 2` variables | **+21,7 %** (`5` casos sin solución en `k <= 2` resueltos solo con `k >= 3`) |
| Distribución por cardinalidad `k` | `k=1`: 15 · `k=2`: 2 · `k=3`: 4 · `k=4`: 1 · `k=5`: 1 |
| Latencia por explicación (ms) | mediana **10,3 ms** · p95 **25,6 ms** · máx **31,5 ms** |

**Ejemplos de salidas con `k >= 3` variables obtenidas en PWR 3L real**:
- **`R103` (`TRIP_OK`, `t=60 s`, `k=3`, `α=100%`)**: si `LVPZ` bajara `50,5 %` (`60,3 → 9,8 %`), `P` bajara `79,6 bar` (`156,7 → 77,0 bar`) y `TRB` subiera `37,5 °C` (`50,0 → 87,5 °C`), cambiaría de `TRANS [E-0]` a `LOCA [E-1, ES-1.2]`.
- **`R29` (`ATWS`, `t=33 s`, `k=4`, `α=100%`)**: si `LVPZ` bajara `54,7 %`, `TBLD` bajara `84,7 %`, `WSTB` bajara `2937 t/h` y `WHPI` subiera `72,3 t/h`, cambiaría de `TRANS [FR-S.1]` a `LOCA [E-1, ES-1.2]` (con nota explícita de que la regla determinista ATWS opera en paralelo).
- **`R95` (`ATWS`, `t=60 s`, `k=5`, `α=90%`)**: si cambiaran conjuntamente `LVPZ`, `P`, `TRB`, `WSTB` y `WHPI`, cambiaría de `TRANS [FR-S.1]` a `LOCA [E-1, ES-1.2]`.

---

## 6. Métricas registradas (`speckit-metricas`)

### 6.1 Sesiones de trabajo

| Sesión | Fase | Duración | Commits | Código | Pruebas |
|---|---|---|---|---|---|
| `20261214-1848-especificar-9074.csv` | `especificar` | 0,25 h | 1 | +0 / −0 | +0 / −0 |
| `20261214-1848-aclarar-ace6.csv` | `aclarar` | 0,25 h | 1 | +0 / −0 | +0 / −0 |
| `20261214-1849-planificar-90b2.csv` | `planificar` | 0,25 h | 1 | +0 / −0 | +0 / −0 |
| `20261214-1850-tareas-396e.csv` | `tareas` | 0,25 h | 1 | +0 / −0 | +0 / −0 |
| `20261214-1852-analizar-8b12.csv` | `analizar` | 0,25 h | 1 | +0 / −0 | +0 / −0 |
| `20261214-1852-implementar-18db.csv` | `implementar` | 0,25 h | 1 | +942 / −0 | +505 / −0 |

### 6.2 Consolidado (`recolectar.ps1`, `calibrar.ps1`, `estimar.ps1`)
- **Puntos de tarea (`016-explicaciones-contrafacticas`)**: **48 PTS** (14 tareas completadas al 100 %).
- **Líneas entregadas (`016`)**: +942 líneas de código de producción, +505 líneas de pruebas, **0 líneas de desperdicio**.
- **Estimación calibrada para 48 PTS**: `0.011 PM` (~1.6 h, rango `1.4 – 1.9 h`).
- **Suite de pruebas**: **9/9** en `tests/contrafacticos/` (con `IANUCLEAR_DATOS`) y **634 pasadas, 37 omitidas, 0 fallos** en la suite global `pytest tests -q`.

---

## 7. Estado Git y Siguientes Pasos

- **Rama actual**: `016-explicaciones-contrafacticas`.
- **Compromiso**: conforme a tu instrucción (*"y luego te doy luz verde para hacer push de la rama y despues merge a main"*), **NO** se ha ejecutado `git push` ni `git merge main`.
- Todo queda confirmado localmente en `016-explicaciones-contrafacticas` esperando tu revisión y luz verde.
