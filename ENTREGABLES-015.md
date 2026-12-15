# Decimoquinta iteración SDD: `015-explicabilidad-shap`

**Actividad**: «Explicabilidad local con SHAP: indicar qué sensores justifican cada diagnóstico, con una frase legible en unidades físicas. Incluir un método de respaldo por oclusión»  
**Responsable**: Abner Arboleda  
**Rama**: `015-explicabilidad-shap` (creada desde `main`) · **Fecha**: 2026-12-14 · **Pull request**: [#13](https://github.com/adarboleda/gestion_proyectos/pull/13) (abierto, sin merge)  
**Herramienta**: GitHub Spec Kit + `speckit-metricas` (`claude-code` 2.1.341 / `claude-sonnet-5-5`) · **Constitución**: v2.0.0, sin cambios  

> **Estado: iteración implementada y verificada; `/speckit-converge` no se ejecutó.**  
> Se ejecutaron las fases `/speckit-specify` → `/speckit-clarify` → `/speckit-plan` → `/speckit-tasks` → `/speckit-analyze` → `/speckit-implement` y los scripts de métricas `sesion`, `puntos` y `recolectar`. Las 35 tareas (`T001`–`T035`, 113 puntos de tarea) están completas. Suite global del repositorio: **657 pasadas, 0 fallos** con `IANUCLEAR_DATOS`, y **634 pasadas, 23 omitidas, 0 fallos** sin él.

---

## 1. Qué pide la tarea y alcance

> **Descripción**:  
> Explicabilidad local con SHAP. Indicar qué sensores justifican cada diagnóstico, con una frase legible en unidades físicas. Incluir un método de respaldo por oclusión.

- **Dominio exclusivo**: reactor **PWR 3L** (Principio IV de la Constitución: no se mezclan plantas) y alcance limitado a LOCA/ATWS. No se modificó ninguno de los paquetes existentes de `src/`; solo se añadió `src/explicabilidad/`.
- **Qué se explica**: el diagnóstico que emite el sistema en un instante: la familia del evento de la **Etapa 1** (`NORM`, `LOCA`, `TRANS`) y, cuando es LOCA, la rama caliente o fría de la **Etapa 2** (`LOCA`, `LOCAC`). Si la Etapa 2 no recibe LOCA devuelve `NO_APLICA` sin calcular nada.
- **Qué entrega**: por cada diagnóstico, hasta 3 sensores que lo justifican (en la Etapa 2, los 2 canales `PWR` y `PWNT`), cada uno con una frase en unidades físicas, por ejemplo:  
  «Caudal de carga (WCHG) subió 45,46 t/h en los últimos 30 s (de 23,24 a 68,70 t/h); por encima de lo normal (23,88 t/h); empuja hacia LOCA (+0,374).»
- **Método de respaldo por oclusión**: se usa cuando SHAP no está instalado, falla o no cumple la aditividad, y se registra el motivo. Además permite contrastar ambos métodos.
- **Consultivo**: la explicación describe la decisión del modelo, **no la causa física del evento**, y no sustituye ni al diagnóstico ni a la regla determinista de ATWS. El aviso va en el reporte, en el JSON y en cada frase del CSV.

---

## 2. Decisiones técnicas clave

Las cuatro primeras se fijaron en `/speckit-clarify` (sección `Clarifications` de [spec.md](specs/015-explicabilidad-shap/spec.md)):

1. **Instantes explicados**: fijos, **+10 s y +30 s** desde el inicio del evento y `t = 60 s` en las corridas NORM.
2. **Referencia de operación normal**: la **mediana por sensor de las corridas NORM de entrenamiento**, escalada con el escalador guardado del modelo. Es el valor al que se «neutraliza» un sensor.
3. **Sensores redundantes**: los pares de los lazos A y B (`THA/THB`, `WFWA/WFWB`, etc.) se tratan **por separado**, con una nota cuando ambos aparecen entre los primeros.
4. **Qué es el aporte**: suma firmada por sensor, en probabilidad de la clase explicada.

Decisiones de diseño:

5. **Cada sensor es un «jugador»** de un juego cooperativo: 26 en la Etapa 1, 2 en la Etapa 2. El valor de una coalición es la probabilidad de la clase explicada y los sensores ausentes se sustituyen, en toda la ventana de 30 s, por la referencia.
6. **SHAP** con `shap.KernelExplainer` (fondo de ceros, instancia de unos, `nsamples = 2048`, semilla fijada y restaurada). Cumple la eficiencia: `Σ aportes = probabilidad − valor_base`. Con 2 jugadores es una enumeración exacta.
7. **Oclusión**: `aporte_j = p(completa) − p(sin j)`.
8. **Un cambio es relevante si supera 3 veces el ruido documentado** del sensor (`RUIDO_MULT = 3`); si no, la frase dice «se mantuvo estable» sin inventar tendencia. Se listan solo los sensores con aporte positivo de al menos `0,01`.
9. **Diagnóstico no firme**: si es `INCIERTO` (Etapa 1) o `UNCERTAIN` (Etapa 2), se explican las **dos clases más probables** y la salida lo dice.
10. **Unidades**: se toman de la documentación experta de Fase 5 (26 sensores). La potencia térmica `PWR` va en `%`. Cuando una unidad no está documentada la frase lo declara («unidad no documentada»), sin inventarla.
11. **Cero fuga**: la referencia usa solo corridas NORM de entrenamiento; se rechaza el modelo si una corrida de prueba figura en entrenamiento o validación (también entre Etapa 1 y Etapa 2); la explicación en `t` no usa filas posteriores. Todo es reproducible con semilla.
12. **Publicación atómica** de los 7 archivos con `preparacion_datos.salida.publicar`: o se publican todos o ninguno.

---

## 3. Fases completadas con GitHub Spec Kit

| # | Fase | Comando Spec Kit | Entregables |
|---|---|---|---|
| 1 | Especificar | `/speckit-specify` | [spec.md](specs/015-explicabilidad-shap/spec.md) (19 requisitos funcionales, 8 criterios de éxito, 4 historias), [requirements.md](specs/015-explicabilidad-shap/checklists/requirements.md) (16/16 PASS) |
| 2 | Aclarar | `/speckit-clarify` | Sección `Clarifications` en `spec.md` (4 decisiones, ver §2) |
| 3 | Planificar | `/speckit-plan` | [plan.md](specs/015-explicabilidad-shap/plan.md), [research.md](specs/015-explicabilidad-shap/research.md), [data-model.md](specs/015-explicabilidad-shap/data-model.md), [cli.md](specs/015-explicabilidad-shap/contracts/cli.md), [salidas.md](specs/015-explicabilidad-shap/contracts/salidas.md), [quickstart.md](specs/015-explicabilidad-shap/quickstart.md) |
| 4 | Tareas y Puntos | `/speckit-tasks` + `puntos.ps1` | [tasks.md](specs/015-explicabilidad-shap/tasks.md) (`T001`–`T035`), [puntos-tarea.csv](specs/015-explicabilidad-shap/puntos-tarea.csv) (**113 PTS**) |
| 5 | Analizar | `/speckit-analyze` | Informe en la conversación (sin archivo); se aplicaron las **8 correcciones** propuestas, tras confirmarlas con el responsable |
| 6 | Implementar | `/speckit-implement` | `src/explicabilidad/`, `tests/explicabilidad/`, comando `explicar-diagnostico` |
| 7 | Convergencia | `/speckit-converge` | **No ejecutada** |

---

## 4. Qué se construyó

### Paquete `src/explicabilidad/` (unas 1260 líneas)
- [`config.py`](src/explicabilidad/config.py): constantes (`K_SENSORES`, `APORTE_MIN`, `NSAMPLES`, `SEMILLA`, `TOL_ADITIVIDAD`, instantes, pares redundantes, motivos de respaldo) y avisos consultivos.
- [`catalogo.py`](src/explicabilidad/catalogo.py): nombre, unidad y ruido de los 26 sensores más `PWR`.
- [`referencia.py`](src/explicabilidad/referencia.py): referencia de operación normal y verificación de que el modelo guardado no tiene fuga.
- [`juego.py`](src/explicabilidad/juego.py): el juego cooperativo (valor de una coalición) para las dos etapas, con validación de la serie.
- [`atribucion.py`](src/explicabilidad/atribucion.py): aportes por SHAP y por oclusión, ordenación y acuerdo entre métodos (coincidencia y correlación de Spearman).
- [`frases.py`](src/explicabilidad/frases.py): frases en unidades físicas, nota de redundancia y mensaje «ningún sensor se destaca».
- [`explicador.py`](src/explicabilidad/explicador.py): `explicar_etapa1` y `explicar_etapa2`, con métodos `auto`, `shap`, `oclusion` y `ambos`, y respaldo con motivo.
- [`evaluacion.py`](src/explicabilidad/evaluacion.py): instantes de prueba, fidelidad frente al azar, acuerdo y tiempos.
- [`reporte.py`](src/explicabilidad/reporte.py): los 7 archivos de salida, con orden determinista y 6 decimales.
- [`cli.py`](src/explicabilidad/cli.py), [`__init__.py`](src/explicabilidad/__init__.py) y [`__main__.py`](src/explicabilidad/__main__.py): comando `explicar-diagnostico` con códigos de salida `0`, `1` y `3`.

### Salidas (`resultados_explicabilidad/`, no se versiona)
`explicaciones.csv`, `resumen_sensores.csv`, `fidelidad.csv`, `acuerdo.csv`, `explicabilidad.json`, `reporte.txt` y `tiempos.csv`.

### Pruebas y configuración (115 pruebas en `tests/explicabilidad/`)
- Unitarias (105): [catálogo](tests/explicabilidad/unit/test_explicabilidad_catalogo.py) (19), [atribución](tests/explicabilidad/unit/test_explicabilidad_atribucion.py) (11), [juego](tests/explicabilidad/unit/test_explicabilidad_juego.py) (11), [frases](tests/explicabilidad/unit/test_explicabilidad_frases.py) (11), [explicador Etapa 1](tests/explicabilidad/unit/test_explicabilidad_explicador_etapa1.py) (12), [explicador Etapa 2](tests/explicabilidad/unit/test_explicabilidad_explicador_etapa2.py) (10), [referencia](tests/explicabilidad/unit/test_explicabilidad_referencia.py) (7), [respaldo](tests/explicabilidad/unit/test_explicabilidad_respaldo.py) (8), [evaluación](tests/explicabilidad/unit/test_explicabilidad_evaluacion.py) (8) y [reporte](tests/explicabilidad/unit/test_explicabilidad_reporte.py) (8).
- Integración (10): [comando con modelos sintéticos](tests/explicabilidad/integration/test_explicabilidad_cli.py) (8) y [con datos reales](tests/explicabilidad/integration/test_explicabilidad_real.py) (2, se omiten sin `IANUCLEAR_DATOS` o sin los modelos guardados).
- [`pyproject.toml`](pyproject.toml) (extra `explicabilidad = ["shap>=0.45"]` y script `explicar-diagnostico`) y [`README.md`](README.md) (nueva sección de la funcionalidad 015).

### Defectos encontrados y corregidos (commits con `Causa: defecto`)
- **Tolerancia de aditividad**: con datos reales, la suma de aportes de SHAP se apartó hasta **4,7e-6** de la probabilidad por la precisión simple (`float32`) del modelo. Se relajó la tolerancia de `1e-6` a `1e-4` y se documentó en `data-model.md`.
- **Cero negativo**: una frase decía «a -0,00 t/h»; ahora un valor que redondea a cero no lleva signo.
- **Pruebas frágiles**: una prueba de evaluación contaba registros en lugar de diagnósticos y fallaba de forma intermitente (un diagnóstico `INCIERTO` explica dos clases); otra usaba un ayudante de formato con la regla anterior del cero negativo.

---

## 5. Resultados con el dataset real (`PWR 3L`)

Ejecución del 2026-12-14 con `modelos/etapa1` y `modelos/etapa2`, semilla `42`, **13 corridas de prueba**, `shap 0.54.1`: **33 diagnósticos explicados, 0 errores de SHAP**, unos **23 s** en total. `modelos/etapa2` hubo que entrenarlo con `entrenar-etapa2` (009) porque no estaba guardado.

**Reproducibilidad**: dos ejecuciones seguidas con la misma semilla dieron archivos **idénticos byte a byte**, salvo `tiempos.csv`.

### 5.1 Qué diagnósticos se explicaron

| Etapa | Familia real | Diagnósticos | Firmes | Resultado |
|---|---|---|---|---|
| 1 | LOCA (LOCA y LOCAC) | 10 | 2 | 8 `INCIERTO` (ninguna clase llega a 0,80 a +10 s o +30 s) |
| 1 | NORM | 3 | 3 | `NORM` |
| 1 | TRANS | 10 | 10 | `TRANS` |
| 2 | LOCA y LOCAC | 10 | 0 | todos `UNCERTAIN` |

### 5.2 Sensores que justifican cada familia (Etapa 1, SHAP)

| Familia | Sensores entre los 3 primeros (veces / diagnósticos) | Aporte medio |
|---|---|---|
| LOCA | `WCHG` (7/10), `WFWA` (7/10), `WFWB` (5/10) | `WCHG` +0,299 |
| TRANS | `WSTA` (8/10), `NSGA` (7/10), `WRCA` (6/10) | `WRCA` +0,175 |
| NORM | `WCHG` (3/3) | +0,032 |

En **4 diagnósticos** ningún sensor alcanza el aporte mínimo de `0,01` y la salida dice «Ningún sensor se destaca».

### 5.3 Fidelidad frente al azar

Caída de la probabilidad al ocluir los 3 sensores señalados, frente a la caída al ocluir 3 sensores al azar (20 sorteos):

| Etapa | Familia | Método | Caída señalados | Caída azar | Supera al azar |
|---|---|---|---|---|---|
| 1 | LOCA | SHAP | 0,518 | 0,049 | 100 % |
| 1 | LOCA | oclusión | 0,361 | 0,049 | 100 % |
| 1 | TRANS | SHAP | 0,284 | 0,007 | **90 %** |
| 1 | TRANS | oclusión | 0,257 | 0,007 | 100 % |
| 1 | NORM | SHAP | 0,044 | 0,007 | 100 % |
| 2 | LOCA | SHAP y oclusión | 0,005 | 0,0003 | 100 % |
| 2 | LOCAC | SHAP y oclusión | 0,003 | 0,0014 | 100 % |

### 5.4 Acuerdo entre SHAP y oclusión

| Etapa | Familia | Coincidencia media de los primeros | Correlación de Spearman media |
|---|---|---|---|
| 1 | LOCA | 2,30 de 3 | 0,74 |
| 1 | NORM | 1,67 de 3 | 0,63 |
| 1 | TRANS | 1,60 de 3 | 0,45 |
| 2 | LOCA y LOCAC | 1,00 de 1 | 1,00 |

### 5.5 Lo que no sale bien (se reporta igual)

- **Muchos diagnósticos LOCA no son firmes** (8 de 10): se explican, pero la explicación acompaña a un diagnóstico `INCIERTO`, no a uno confirmado. Es un resultado del modelo de 005, no de esta funcionalidad.
- **El acuerdo entre métodos es solo moderado**, sobre todo en TRANS (correlación 0,45). Una posible causa son los pares redundantes de los lazos A y B, que pueden repartirse el aporte de forma distinta; **no se verificó**.
- **La explicación de la Etapa 2 es débil**: los aportes son de `+0,001` a `+0,005` en probabilidad, porque el modelo de 009 apenas distingue las ramas. Con solo 2 jugadores, SHAP es exacto y su primer sensor siempre coincide con el de oclusión, así que ese acuerdo de `1,00` **no aporta información**. No debe leerse como una explicación fiable de la rama.
- **Pocas corridas de prueba (13)**: las frecuencias y fracciones son orientativas, no estadísticas.
- **No es causal**: indica qué sensores pesan en la decisión del modelo, no qué causó el evento.

### 5.6 Tiempos (dependen de la máquina; mediana / percentil 95)

| Etapa | Método | Explicaciones | Mediana | P95 |
|---|---|---|---|---|
| 1 | oclusión | 23 | 0,006 s | 0,012 s |
| 1 | SHAP | 23 | 0,133 s | 0,247 s |
| 2 | oclusión | 10 | 0,012 s | 0,018 s |
| 2 | SHAP | 10 | 0,022 s | 0,025 s |

Equipo: Windows 11, CPU, PyTorch `2.15.0+cpu`, `numpy 2.5.4`, `scikit-learn 1.9.1`, `shap 0.54.1`.

---

## 6. Métricas registradas (`speckit-metricas`)

### 6.1 Sesiones de trabajo

| Sesión | Fase | Duración | Modelo | Código | Pruebas |
|---|---|---|---|---|---|
| `20261214-1529-especificar-c6fb.csv` | `especificar` | 0,25 h | `claude-sonnet-5-5` | +0 / −0 | +0 / −0 |
| `20261214-1531-aclarar-ee59.csv` | `aclarar` | 0,25 h | `claude-sonnet-5-5` | +0 / −0 | +0 / −0 |
| `20261214-1532-planificar-c181.csv` | `planificar` | 0,25 h | `claude-sonnet-5-5` | +0 / −0 | +0 / −0 |
| `20261214-1536-tareas-d442.csv` | `tareas` | 0,25 h | `claude-sonnet-5-5` | +0 / −0 | +0 / −0 |
| `20261214-1537-analizar-7cbe.csv` | `analizar` | 0,25 h | `claude-sonnet-5-5` | +0 / −0 | +0 / −0 |
| `20261214-1541-implementar-36a3.csv` | `implementar` | 0,75 h | `claude-sonnet-5-5` | +1282 / −19 | +1329 / −14 |

Las sesiones de las cinco primeras fases se abrieron automáticamente con el valor por defecto de `0,25 h`; **no son cronometradas**. La de `implementar` es el cálculo automático entre las 15:41 y las 16:25. Es probable que el tiempo real de la iteración sea mayor que las **2,0 h** registradas.

### 6.2 Consolidado (`puntos.ps1`, `recolectar.ps1`, `estimar.ps1`)

- **Puntos de tarea (`015-explicabilidad-shap`)**: **113 PTS** (35 tareas completadas, 19 paralelas), sin tareas agregadas ni eliminadas tras el plan y sin tareas clasificadas por heurística (todas por agente).
- **Líneas entregadas**: +1282 de código de producción (+1329 de pruebas); 1263 sobrevivientes.
- **Desperdicio**: **19 líneas eliminadas** (17 por requisito y 2 por defecto), es decir una **tasa de 1,48 %**.
- **Commits**: 22 contados por `recolectar` (2026-12-14); después se añadieron los de métricas y de este documento.
- **Estimación calibrada para 113 PTS** (modelo `puntos_tarea`, n = 11, MMRE 0,1565): **0,015 PM** (~2,3 h, rango 2,0 – 2,7 h), 0,19 meses calendario. Registrado: 2,0 h.
- **Suite de pruebas**: `115` pruebas en `tests/explicabilidad/` (113 pasan y 2 de datos reales se omiten sin `IANUCLEAR_DATOS`); suite global **657 pasadas** con datos reales y **634 pasadas, 23 omitidas** sin ellos; **0 fallos** en ambos casos.

### 6.3 Datos que no están registrados

No se inventó nada: **tokens** y **costo en dólares** no se registraron porque la herramienta no los informa con certeza (el costo del consolidado sale en 0 por eso, no porque fuera cero); los **factores COCOMO** y el **nivel de razonamiento** quedaron vacíos (decisión del responsable); las **horas del agente** no se registraron.

---

## 7. Estado Git y siguientes pasos

- **Rama**: `015-explicabilidad-shap`, ya subida a `origin`. **Pull request**: [#13](https://github.com/adarboleda/gestion_proyectos/pull/13), abierto contra `main`; **no se hizo merge**.
- El PR #12 (007) sigue abierto y ambos tocan `README.md` y `metricas/`: al mergear el segundo pueden aparecer conflictos.
- Pendiente opcional: `/speckit-converge` y la medición de tiempo real, si se quiere un registro más fiel de las horas.
