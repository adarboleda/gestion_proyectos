# Decimosexta iteración SDD (evaluación integrada): `016-evaluacion-integrada-fase4`

**Actividad**: «Evaluación integrada de la Fase 4 y documentación. Ejecutar el asistente sobre todo el conjunto de prueba, guardar las recomendaciones y explicaciones, y documentar resultados y limitaciones»  
**Responsable**: Abner Arboleda  
**Rama**: `016-evaluacion-integrada-fase4` (creada desde `015-explicabilidad-shap`) · **Fecha**: 2026-12-14 · **Pull request**: [#14](https://github.com/adarboleda/gestion_proyectos/pull/14) (abierto, sin merge)    
**Herramienta**: GitHub Spec Kit + `speckit-metricas` (`claude-code` 2.1.341 / `claude-sonnet-5-5`) · **Constitución**: v2.0.0, sin cambios  

> Nota: el número 016 también lo usa `016-explicaciones-contrafacticas` (otro integrante, [ENTREGABLES-016.md](ENTREGABLES-016.md)); son dos funcionalidades distintas y esta conserva el nombre de su carpeta en `specs/`.

> **Estado: iteración implementada y verificada; `/speckit-converge` no se ejecutó.**  
> Se ejecutaron las fases `/speckit-specify` → `/speckit-clarify` → `/speckit-plan` → `/speckit-tasks` → `/speckit-analyze` → `/speckit-implement` y los scripts de métricas `sesion`, `puntos` y `recolectar`. Las 29 tareas (`T001`–`T029`, 83 puntos de tarea) están completas. Suite global del repositorio: **738 pasadas, 0 fallos con `IANUCLEAR_DATOS`**, y **708 pasadas, 30 omitidas, 0 fallos sin él**.

---

## 1. Qué pide la tarea y alcance

> **Descripción**:  
> Evaluación integrada de la Fase 4 y documentación. Ejecutar el asistente sobre todo el conjunto de prueba, guardar las recomendaciones y explicaciones, y documentar resultados y limitaciones.

- **Dominio exclusivo**: reactor **PWR 3L** (Principio IV de la Constitución) y alcance limitado a LOCA/ATWS. No se modificó ninguno de los paquetes existentes de `src/`; solo se añadió `src/evaluacion_fase4/` (`git diff --stat 015-explicabilidad-shap -- src/` solo muestra ese paquete).
- **Qué hace**: el comando `evaluar-fase4` recorre las **13 corridas de prueba** segundo a segundo (300 segundos por corrida, 3 900 filas) y reúne, con las piezas ya construidas, el diagnóstico de la Etapa 1 (005), la rama de la Etapa 2 (009) cuando la Etapa 1 diagnostica LOCA, la decisión causal de la regla de ATWS (006), el procedimiento de emergencia (014), las alertas térmicas posteriores al disparo con el estimador de 012 (contrastadas con las curvas reales) y la explicación de los sensores de 015.
- **Qué entrega**: ocho archivos en `resultados_evaluacion_fase4/` (no se versiona): `linea_tiempo.csv`, `explicaciones.csv`, `explicaciones.json`, `resumen_familias.csv`, `alertas.csv`, `resumen.json`, `reporte.txt` y `tiempos.csv`; y la documentación de resultados y limitaciones en el [README](README.md) y en este entregable.
- **Consultivo**: «Recomendación consultiva: el operador valida y decide; el sistema no actúa sobre la planta». La salida nunca sustituye la regla de ATWS ni al operador, y las explicaciones describen la decisión del modelo, no la causa física del evento. El aviso va en el reporte, en el JSON y en las filas del CSV.

---

## 2. Decisiones técnicas clave

Las cuatro primeras se fijaron en `/speckit-clarify` (sección `Clarifications` de [spec.md](specs/016-evaluacion-integrada-fase4/spec.md)):

1. **Instantes**: la recomendación se guarda en **cada segundo** y la explicación solo en los instantes fijos de 015 (+10 s y +30 s desde el inicio del evento; `t = 60 s` en NORM), para que la salida sea manejable y comparable con 015.
2. **ATWS causal**: la decisión de la regla es `sin demanda` antes de la señal de demanda, `en espera` hasta cumplirse la espera y `posible ATWS` o `sin ATWS` después. FR-S.1 no se recomienda antes de que la regla lo decida.
3. **Metas**: se reutilizan las de 008 y 009 (`diagnostico_10s`, `atws_3s`, errores de confianza alta) medidas sobre la recomendación integrada, con una comprobación cruzada contra las funciones de 008 (`coincide_con_008`).
4. **Alertas**: las alertas térmicas (límites propuestos DNBR < 1,3 y PCT > 1204 °C) se contrastan con las **curvas reales del simulador**, solo desde la demanda de disparo.

Decisiones de diseño:

5. **Diagnóstico por segundo**: la familia con p ≥ 0,80 o `INCIERTO`; los segundos 0 a 4 son `SIN_DIAGNOSTICO` (no hay ventana completa). La Etapa 2 solo se ejecuta si el diagnóstico es LOCA; en otro caso queda `NO_APLICA`.
6. **Conflicto regla–Etapa 1**: si la regla dice «posible ATWS» y la Etapa 1 no diagnostica TRANS, se registra el conflicto y **no se resuelve**; la tabla de procedimientos de 014 se mantiene fija.
7. **Procedimiento esperado**: se calcula con la tabla de 014 a partir de la familia real desde la falla (antes de la falla y en NORM, ninguno). Se compara con el recomendado como `coincide`, `ninguno` (no se recomendó o `INCIERTO`) o `distinto`.
8. **Sin fuga de datos**: los tres modelos guardados se verifican contra el reparto; si una corrida de prueba figura en entrenamiento o validación, el comando se detiene con «FUGA DE DATOS» y no publica nada. La regla de ATWS se calibra en el proceso solo con entrenamiento y la recomendación en `t` no usa filas posteriores.
9. **Falla segura y publicación atómica**: si falta un modelo (por ejemplo `modelos/estimador_termico`), código 1 con el comando para obtenerlo y sin crear la carpeta de salida; los ocho archivos se publican juntos o ninguno (`preparacion_datos.salida.publicar`), con 6 decimales y orden determinista.
10. **Respaldo**: `--sin-shap` explica todo por oclusión y lo declara.

---

## 3. Fases completadas con GitHub Spec Kit

| # | Fase | Comando Spec Kit | Entregables |
|---|---|---|---|
| 1 | Especificar | `/speckit-specify` | [spec.md](specs/016-evaluacion-integrada-fase4/spec.md) (23 requisitos funcionales, 10 criterios de éxito, 5 historias), [requirements.md](specs/016-evaluacion-integrada-fase4/checklists/requirements.md) |
| 2 | Aclarar | `/speckit-clarify` | Sección `Clarifications` en `spec.md` (4 decisiones, ver §2) |
| 3 | Planificar | `/speckit-plan` | [plan.md](specs/016-evaluacion-integrada-fase4/plan.md), [research.md](specs/016-evaluacion-integrada-fase4/research.md), [data-model.md](specs/016-evaluacion-integrada-fase4/data-model.md), [contracts/](specs/016-evaluacion-integrada-fase4/contracts/), [quickstart.md](specs/016-evaluacion-integrada-fase4/quickstart.md) |
| 4 | Tareas y Puntos | `/speckit-tasks` + `puntos.ps1` | [tasks.md](specs/016-evaluacion-integrada-fase4/tasks.md) (`T001`–`T029`), [puntos-tarea.csv](specs/016-evaluacion-integrada-fase4/puntos-tarea.csv) (**83 PTS**) |
| 5 | Analizar | `/speckit-analyze` | Informe en la conversación (sin archivo); se aplicaron las **correcciones C1–C7** propuestas, tras confirmarlas con el responsable |
| 6 | Implementar | `/speckit-implement` | `src/evaluacion_fase4/`, `tests/evaluacion_fase4/`, comando `evaluar-fase4`, README y este entregable |
| 7 | Convergencia | `/speckit-converge` | **No ejecutada** |

---

## 4. Qué se construyó

### Paquete `src/evaluacion_fase4/` (1 265 líneas)
- [`config.py`](src/evaluacion_fase4/config.py): constantes (semilla, los ocho artefactos, estados de ATWS, fases, columnas de la línea de tiempo) y avisos importados de 015.
- [`componentes.py`](src/evaluacion_fase4/componentes.py): carga los tres modelos y el estimador, verifica que no haya fuga y calibra la regla de ATWS solo con entrenamiento.
- [`linea_tiempo.py`](src/evaluacion_fase4/linea_tiempo.py): una fila por corrida y segundo con el diagnóstico, la rama, la decisión de ATWS, el procedimiento (esperado y recomendado), las alertas estimadas y reales y el aviso.
- [`explicaciones.py`](src/evaluacion_fase4/explicaciones.py): explicaciones en los instantes fijos, con SHAP o por oclusión, y su coincidencia con la línea de tiempo.
- [`resumen.py`](src/evaluacion_fase4/resumen.py): indicadores por familia real y fase, metas heredadas, regla de ATWS, Etapa 2, alertas y limitaciones.
- [`reporte.py`](src/evaluacion_fase4/reporte.py): los ocho archivos de salida.
- [`cli.py`](src/evaluacion_fase4/cli.py), [`__init__.py`](src/evaluacion_fase4/__init__.py) y [`__main__.py`](src/evaluacion_fase4/__main__.py): comando `evaluar-fase4` con opciones `--origen`, `--modelos`, `--salida`, `--semilla` y `--sin-shap` y códigos de salida `0`, `1` y `3`.

### Pruebas y configuración (81 pruebas en `tests/evaluacion_fase4/`)
- Unitarias: [componentes y fuga](tests/evaluacion_fase4/unit/test_fase4_componentes.py), [línea de tiempo](tests/evaluacion_fase4/unit/test_fase4_linea_tiempo.py), [explicaciones](tests/evaluacion_fase4/unit/test_fase4_explicaciones.py), [resumen](tests/evaluacion_fase4/unit/test_fase4_resumen.py) y [reporte](tests/evaluacion_fase4/unit/test_fase4_reporte.py).
- Integración: [comando con modelos sintéticos](tests/evaluacion_fase4/integration/test_fase4_cli.py) y [con datos reales](tests/evaluacion_fase4/integration/test_fase4_real.py) (7 pruebas, se omiten sin `IANUCLEAR_DATOS`).
- [`pyproject.toml`](pyproject.toml) (script `evaluar-fase4`), [`.gitignore`](.gitignore) y [`README.md`](README.md) (nueva sección de la funcionalidad 016).

### Defectos encontrados y corregidos (los que reescribieron código llevan `Causa: defecto`)
- **Columnas pegadas en el reporte**: «Abstenc.Error» y «Proc. okProc. ning.» salían unidas; se ensancharon las columnas y se añadió una prueba.
- **Tolerancia de las pruebas con datos reales**: los archivos publican 6 decimales y la prueba comparaba con `1e-9` (68,699997 frente a 68,69999694…); se pasó a `1e-6`.
- **Alertas sin casos positivos**: con los datos reales ninguna corrida alcanza los límites térmicos; el reporte no lo decía. Ahora lo declara como limitación y publica el mínimo de DNBR y el máximo de PCT desde la demanda.
- **Prueba propia errónea**: una prueba esperaba la meta de errores de confianza alta cumplida con un clasificador constante en NORM; la definición documentada cuenta ese caso como error, se corrigió la prueba.

---

## 5. Resultados con el dataset real (`PWR 3L`)

Ejecución del 2026-12-14 con los modelos `etapa1`, `etapa2` y `estimador_termico`, semilla `42`, **13 corridas de prueba** (3 NORM, 5 LOCA o LOCAC y 5 transitorios con disparo, TRIP_OK o ATWS), `shap 0.54.1`: **27,2 s** medidos por el comando (≈ 35 s de reloj de pared). `modelos/estimador_termico` hubo que entrenarlo con `entrenar-estimador-termico` (012) porque no estaba guardado.

**Reproducibilidad**: dos ejecuciones seguidas con la misma semilla dieron archivos **idénticos**, salvo `tiempos.csv`.

### 5.1 Qué recomienda el asistente frente a la clase real (segundos con diagnóstico, τ ≥ 5)

| Familia real | Fase | Corridas | Segundos | Correcto | Abstención | Error con p ≥ 0,80 | Procedimiento coincide | Procedimiento distinto |
|---|---|---|---|---|---|---|---|---|
| LOCA | antes de la falla | 5 | 175 | 0 | 175 | 0 | 0 | 0 |
| LOCA | desde la falla | 5 | 1 300 | 765 | 535 | 0 | 765 | 0 |
| NORM | sin falla | 3 | 885 | 446 | 439 | 0 | 446 | 0 |
| TRANS | antes de la falla | 5 | 132 | 0 | 132 | 0 | 0 | 0 |
| TRANS | desde la falla | 5 | 1 343 | 1 263 | 80 | 0 | 1 225 | 38 |

### 5.2 Metas heredadas de 008 y 009

| Meta | Resultado | Estado |
|---|---|---|
| Diagnóstico correcto en ≤ 10 s desde la falla (008) | 5 de 10 (50 %) | **no cumple** |
| ATWS reconocido por la regla en ≤ 3 s desde la demanda (008) | 3 de 3 (100 %) | cumple |
| Sin errores de confianza alta (005 y 009) | 13 de 13 corridas | cumple |

Las dos primeras coinciden con las funciones de 008 sobre las mismas probabilidades (`coincide_con_008`, comprobado también por una prueba de integración).

### 5.3 Regla de ATWS, Etapa 2 y alertas térmicas

- **Regla de ATWS**: 3 de 3 ATWS reconocidos y 0 falsas alarmas en las otras 10 corridas. **73 segundos de conflicto** regla–Etapa 1, todos en R96.
- **Etapa 2** (1 300 segundos de LOCA o LOCAC posteriores a la falla): 765 `UNCERTAIN`, 535 sin ejecutar y 0 con rama correcta o equivocada.
- **Alertas térmicas**: 9 de 13 corridas tienen demanda de disparo, pero **ninguna alcanza los límites**, ni con la estimación ni con las curvas reales (desde la demanda: DNBR real mínimo 1,733 y estimado 1,426; PCT real máximo 552,4 °C y estimado 548,2 °C). Aciertos, falsas alarmas y omisiones valen 0.

### 5.4 Explicaciones

23 instantes explicados en la Etapa 1 (15 con diagnóstico firme y 8 `INCIERTO`) y 2 en la Etapa 2 (`UNCERTAIN`); **35 explicaciones con SHAP y 0 por oclusión**, con los 23 instantes esperados dentro de las 300 filas. Los sensores más citados son `WCHG`, `WFWA` y `WFWB` en LOCA y `WRCA`, `WSTA` y `NSGA` en TRANS.

### 5.5 Comprobación manual (SC-005)

Con un script aparte, sin usar el código de `evaluacion_fase4`: (a) los cinco grupos de `resumen_familias.csv` se recontaron desde `linea_tiempo.csv` y coinciden; (b) se revisó una corrida de cada clase (R33 NORM, R44 LOCA, R29 ATWS, R103 TRIP_OK) y los diagnósticos, procedimientos y decisiones de ATWS cuadran con el resumen; (c) los 28 valores de sensores citados en las frases de R19, R29, R33, R44 y R103 coinciden con los datos de la corrida. Detalle en [quickstart.md](specs/016-evaluacion-integrada-fase4/quickstart.md).

### 5.6 Lo que no sale bien (se reporta igual)

- **La meta de diagnóstico en 10 s no se cumple** (5 de 10): la mitad de las corridas de evento con falla conocida no se confirman (≥ 0,80 en τ − 1 y τ) en 10 s desde la falla. Es un resultado de los modelos de 005 y 008, no de esta funcionalidad.
- **Mucha abstención**: 439 de 885 segundos de las corridas NORM y 535 de 1 300 segundos LOCA posteriores a la falla quedaron `INCIERTO`; en NORM la probabilidad se queda cerca de 0,79. Se evita el error de confianza alta a costa de no recomendar.
- **La Etapa 2 nunca decide con confianza** (765 segundos `UNCERTAIN`), coherente con el reporte de 009.
- **Las alertas térmicas no se pudieron contrastar**: ninguna corrida de prueba alcanza los límites propuestos, así que el contraste no tiene casos positivos y **no demuestra que las alertas funcionen**; además los límites siguen sin validar con la experta.
- **38 segundos con procedimiento «distinto»** en TRANS: se espera FR-S.1 desde la falla en las corridas ATWS, pero la regla solo decide tras la demanda de disparo más su espera; es una limitación de la comparación, no un error de la regla.
- **Conflicto regla–Etapa 1** (73 segundos en R96): se registra sin resolverlo.
- **Pocas corridas de prueba (13)**: las proporciones son orientativas, no estadísticas. Y la explicación **no es causal**.

---

## 6. Métricas registradas (`speckit-metricas`)

### 6.1 Sesiones de trabajo

| Sesión | Fase | Duración | Modelo | Código | Pruebas |
|---|---|---|---|---|---|
| `20261214-1634-especificar-e2d6.csv` | `especificar` | 0,25 h | `claude-sonnet-5-5` | +0 / −0 | +0 / −0 |
| `20261214-1641-aclarar-7507.csv` | `aclarar` | 0,25 h | `claude-sonnet-5-5` | +0 / −0 | +0 / −0 |
| `20261214-1653-planificar-2dc4.csv` | `planificar` | 0,25 h | `claude-sonnet-5-5` | +0 / −0 | +0 / −0 |
| `20261214-1657-tareas-ac79.csv` | `tareas` | 0,25 h | `claude-sonnet-5-5` | +0 / −0 | +0 / −0 |
| `20261214-1659-analizar-8b4f.csv` | `analizar` | 0,25 h | `claude-sonnet-5-5` | +0 / −0 | +0 / −0 |
| `20261214-1702-implementar-ed1e.csv` | `implementar` | 0,5 h | `claude-sonnet-5-5` | +1273 / −8 | +1309 / −4 |

Las sesiones de las cinco primeras fases se abrieron automáticamente con el valor por defecto de `0,25 h`; **no son cronometradas**. La de `implementar` es el cálculo automático entre las 17:02 y las 17:33. Es probable que el tiempo real de la iteración sea distinto de las **1,75 h** registradas.

### 6.2 Consolidado (`puntos.ps1`, `recolectar.ps1`, `estimar.ps1`)

- **Puntos de tarea (`016-evaluacion-integrada-fase4`)**: **83 PTS** (29 tareas completadas), sin tareas agregadas ni eliminadas tras el plan y sin tareas clasificadas por heurística (todas por agente).
- **Líneas entregadas**: +1273 de código de producción (+1309 de pruebas); 1265 sobrevivientes.
- **Desperdicio**: **8 líneas eliminadas**, todas por defecto (correcciones del reporte), es decir una tasa de 0,63 %.
- **Commits**: 16 en la sesión de implementación contados por `recolectar` (2026-12-14); después se añadieron los de métricas y de este documento.
- **Estimación calibrada para 83 PTS** (modelo `puntos_tarea`): **0,014 PM** (~2,1 h, rango 1,7 – 2,4 h), 0,17 meses calendario. Registrado: 1,75 h.
- **Suite de pruebas**: 81 pruebas en `tests/evaluacion_fase4/` (74 pasan y 7 de datos reales se omiten sin `IANUCLEAR_DATOS`); suite global **738 pasadas** con datos reales y **708 pasadas, 30 omitidas** sin ellos; **0 fallos** en ambos casos.

### 6.3 Datos que no están registrados

No se inventó nada: **tokens** y **costo en dólares** no se registraron porque la herramienta no los informa con certeza (el costo del consolidado sale en 0 por eso, no porque fuera cero); los **factores COCOMO** y el **nivel de razonamiento** quedaron vacíos (decisión del responsable); las **horas del agente** no se registraron.

---

## 7. Estado Git y siguientes pasos

- **Rama**: `016-evaluacion-integrada-fase4`, subida a `origin`. **Pull request**: [#14](https://github.com/adarboleda/gestion_proyectos/pull/14), abierto contra `main`; **no se hizo merge**.
- Los PR #12 (007) y #13 (015) ya están integrados en `main`. La rama incorpora `main` (con 015, 013 y 007) y se resolvieron los conflictos de `pyproject.toml` y `README.md`, conservando los scripts y las secciones de todas las funcionalidades.
- **Colisión de número**: `main` ya trae `016-explicaciones-contrafacticas` (otro integrante), con su `ENTREGABLES-016.md`. Este entregable se llama `ENTREGABLES-016-evaluacion-integrada-fase4.md` para no pisarlo; las dos funcionalidades son independientes (`src/contrafacticos/` y `src/evaluacion_fase4/`).
- Pendiente opcional: `/speckit-converge`, la validación de los límites térmicos y de la tabla de procedimientos con la experta, y la medición de tiempo real si se quiere un registro más fiel de las horas.
