# Documentación del Proyecto `IANuclear` (`P02`)

Documentación técnica sobre **qué hace el proyecto**, **cómo funciona**, **cómo se levanta**, y **dónde están especificadas y cómo operan las partes de métricas y estimación** (`speckit-metricas`).

> Ubicada en `documentacion_proyecto/` (independiente de `docs/`), sin modificar código fuente, especificaciones, sesiones ni factores COCOMO.

---

## 1. ¿Qué hace en sí el proyecto?

**`IANuclear`** (`P02`) es un **Sistema Consultivo de Apoyo a la Decisión (IDSS)** para la detección temprana, diagnóstico y seguimiento de márgenes térmicos durante transitorios y accidentes en un reactor nuclear de agua a presión de 3 lazos (**PWR 3L**), desarrollado bajo metodología **Spec-Driven Development (SDD)** con GitHub Spec Kit.

Sus capacidades principales son:

1. **Preparación estricta sin fuga de datos (`001`–`004`)**:
   - Ingesta corridas de simulación (`NPPAD` y `PWR 3L`), verifica el paso de muestreo temporal (`TIME`) y detiene el proceso si no es constante.
   - Divide las corridas por escenario completo (sin mezclar instantes de una misma corrida entre entrenamiento, validación y prueba) y normaliza las 26 variables físicas usando **solo** el conjunto de entrenamiento.
2. **Diagnóstico jerárquico y regla determinista ATWS (`005`–`009`)**:
   - **Etapa 1 (`clasificador_etapa1`)**: clasificador secuencial (Bi-LSTM) con detección temporal desde la falla (`tiempo_deteccion`) y abstención explícita **`INCIERTO`** por debajo del umbral de confianza (80 %).
   - **Etapa 2 (`clasificador_etapa2`)**: Bi-LSTM especializada que separa `LOCA` (rama caliente) de `LOCAC` (rama fría) con canales de desviación pico `PWR` y `PWNT`, absteniéndose como **`UNCERTAIN`** si la confianza es `< 80 %`.
   - **Regla ATWS (`regla_atws`)**: regla determinista que evalúa omisión de *scram* tras disparo.
3. **Márgenes térmicos en tiempo real (`012`)**:
   - **FNN-SELU con penalización física (`estimador_termico` / `busqueda_fnn`)**: estima en cada segundo `DNBR(t)` y `PCT(t)` sin ejecutar el simulador termohidráulico, acotando físicamente las salidas para evitar valores no físicos (como `DNBR <= 0`).
4. **Recomendación consultiva de procedimientos y alertas (`014`)**:
   - **`mapeo_eop`**: traduce el diagnóstico combinado (Etapa 1 + Etapa 2 + ATWS) al procedimiento de emergencia Westinghouse correspondiente (`E-0`, `E-1, ES-1.2`, `FR-S.1`, `NORM` o `INCIERTO`) y genera alertas térmicas post-disparo (`t >= t_disparo`, límites `DNBR < 1.3` y `PCT > 1204 °C`).
5. **Explicabilidad y contrafácticos (`015`–`016`)**:
   - **Explicabilidad local (`explicabilidad`)**: identifica qué sensores aportan más al diagnóstico usando SHAP (con respaldo automático determinista por oclusión).
   - **Explicaciones contrafácticas (`contrafacticos`)**: calcula qué variables físicas (incluyendo combinaciones de más de 2 variables, `k = 1..max_variables`) y en qué magnitud tendrían que cambiar para modificar el procedimiento recomendado.
6. **Evaluación integral y consola bilingüe (`007`, `011`, `013`, `016`, `017`)**:
   - Medición de latencia extremo a extremo (`latencia_extremo`), matriz de confusión y validación cruzada (`evaluacion_diagnostico`), evaluación integrada de Fase 4 (`evaluacion_fase4`) e informe de Hito 1 (`informe_hito1`).
   - **Consola del operador bilingüe ES/EN (`consola_operador`)**: genera una página HTML5 autocontenida (`consola_operador.html`) offline con reproducción segundo a segundo (`t = 0..299 s`), curvas SVG `DNBR(t)` y `PCT(t)`, alertas, EOP, explicaciones y selector de idioma `ES / EN`.

---

## 2. Arquitectura y Funcionamiento Interno

Todos los módulos de producción viven en `src/` y sus pruebas en `tests/`. Los puntos de entrada CLI están declarados en `pyproject.toml`:

| Paquete (`src/`) | Comando CLI (`pyproject.toml`) | Rol en el pipeline |
|---|---|---|
| `preparacion_datos` | `preparar-datos` | Carga y partición inicial de datos NPPAD |
| `preparacion_pwr3l` | `preparar-pwr3l` | Verificación de `TIME`, división por corrida y normalización solo en `train` |
| `clasificador_etapa1` | `entrenar-etapa1` | Entrenamiento/inferencia Etapa 1 (`NORM`, `LOCA`, `TRANS`, `INCIERTO`) |
| `regla_atws` | `evaluar-regla-atws` | Evaluación determinista de condición ATWS |
| `tiempo_deteccion` | `medir-tiempo-deteccion` | Tiempo de detección desde el inicio real de la falla |
| `clasificador_etapa2` | `entrenar-etapa2` | Subclasificador `LOCA` vs `LOCAC` (`PWR`/`PWNT`, abstención `< 80 %`) |
| `evaluacion_diagnostico` | `evaluar-diagnostico` | Exactitud global, abstenciones, errores de alta confianza y CV |
| `busqueda_fnn` | `buscar-tamano-fnn` | Búsqueda de arquitectura del estimador térmico |
| `estimador_termico` | `entrenar-estimador-termico` | FNN-SELU con penalización física para `DNBR(t)` y `PCT(t)` |
| `latencia_extremo` | `medir-latencia` | Benchmark de latencia extremo a extremo en CPU |
| `informe_hito1` | `informe-hito1` | Reporte consolidado del Hito 1 |
| `mapeo_eop` | *(librería importada)* | Mapeo de diagnóstico a EOP y alertas térmicas post-disparo |
| `explicabilidad` | `explicar-diagnostico` | Atribución de sensores (SHAP / oclusión) |
| `evaluacion_fase4` | `evaluar-fase4` | Evaluación integrada de la Fase 4 |
| `contrafacticos` | `explicar-contrafacticos` | Búsqueda de cambios mínimos contrafácticos (`k = 1..max_variables`) |
| `consola_operador` | `construir-consola` | Generador de `consola_operador.html` y `datos_consola.json` ES/EN |

Flujo de datos simplificado:

```text
Dataset PWR 3L ──► preparacion_pwr3l (train/val/test sin fuga, paso TIME cte)
                        │
        ┌───────────────┼───────────────────┐
        ▼               ▼                   ▼
  clasificador_etapa1  clasificador_etapa2  estimador_termico (DNBR/PCT)
        │               │                   │
        └───────┬───────┘                   │
                ▼                           ▼
         regla_atws + mapeo_eop ◄───────────┘
                │
        ┌───────┴───────────────────────────┐
        ▼                                   ▼
  explicabilidad + contrafacticos     consola_operador (HTML5 offline ES/EN)
```

---

## 3. Cómo se levanta y ejecuta el proyecto

### 3.1 Requisitos previos
- **Python `>= 3.11`** (el entorno actual del proyecto usa `.venv` con Python `3.12`).
- Gestor de paquetes **`uv`** (o `pip` estándar).
- Dataset real **`PWR 3L`** disponible localmente (por ejemplo en `C:\Users\Administrador\Desktop\Nuecleare\IA-Nuclear\PWR 3L`).
- Para métricas y estimación en Windows: **Git** y **PowerShell 5.1** (o `pwsh` en Linux/macOS).

### 3.2 Instalación del entorno

Desde la raíz del repositorio (`c:\Users\Administrador\Desktop\gestion\gestion_proyectos`):

```powershell
# Crear entorno virtual si no existe
uv venv .venv

# Instalar dependencias base + entrenamiento PyTorch + pruebas + explicabilidad
uv pip install --python .venv\Scripts\python.exe -e ".[dev,modelo,explicabilidad]"
```

*(Nota: si ya tienes los paquetes instalados en `.venv` y solo quieres registrar los scripts CLI locales sin acceso a red, usa `uv pip install --python .venv\Scripts\python.exe --no-build-isolation --no-deps -e .`).*

### 3.3 Ejecución del pipeline y consola del operador

1. **Preparar datos y entrenar modelos** (si no existen ya en `modelos/`):
   ```powershell
   .venv\Scripts\preparar-pwr3l.exe --origen "C:\Users\Administrador\Desktop\Nuecleare\IA-Nuclear\PWR 3L"
   .venv\Scripts\entrenar-etapa1.exe --origen "C:\Users\Administrador\Desktop\Nuecleare\IA-Nuclear\PWR 3L" --salida modelos\etapa1
   .venv\Scripts\entrenar-etapa2.exe --origen "C:\Users\Administrador\Desktop\Nuecleare\IA-Nuclear\PWR 3L" --salida modelos\etapa2
   .venv\Scripts\entrenar-estimador-termico.exe --origen "C:\Users\Administrador\Desktop\Nuecleare\IA-Nuclear\PWR 3L" --salida modelos\estimador_termico
   ```

2. **Evaluaciones y explicabilidad** (opcional según el módulo a demostrar):
   ```powershell
   .venv\Scripts\evaluar-diagnostico.exe --origen "C:\Users\Administrador\Desktop\Nuecleare\IA-Nuclear\PWR 3L"
   .venv\Scripts\explicar-diagnostico.exe --origen "C:\Users\Administrador\Desktop\Nuecleare\IA-Nuclear\PWR 3L"
   .venv\Scripts\explicar-contrafacticos.exe --origen "C:\Users\Administrador\Desktop\Nuecleare\IA-Nuclear\PWR 3L" --etapa1 modelos\etapa1 --salida resultados_contrafacticos --max-variables 5
   .venv\Scripts\evaluar-fase4.exe --origen "C:\Users\Administrador\Desktop\Nuecleare\IA-Nuclear\PWR 3L"
   ```

3. **Levantar la consola del operador bilingüe (ES / EN)**:
   ```powershell
   .venv\Scripts\construir-consola.exe --origen "C:\Users\Administrador\Desktop\Nuecleare\IA-Nuclear\PWR 3L" --etapa1 modelos\etapa1 --etapa2 modelos\etapa2 --estimador modelos\estimador_termico --salida resultados_consola
   ```
   No requiere servidor web: basta abrir `resultados_consola\consola_operador.html` directamente en cualquier navegador (Chrome, Edge, Firefox).

4. **Ejecutar la suite de pruebas**:
   ```powershell
   # Pruebas unitarias y de integración sintéticas (sin dataset externo)
   .venv\Scripts\python.exe -m pytest tests -q

   # Incluyendo las pruebas sobre el dataset real PWR 3L
   $env:IANUCLEAR_DATOS = "C:\Users\Administrador\Desktop\Nuecleare\IA-Nuclear"
   .venv\Scripts\python.exe -m pytest tests -v
   ```

---

## 4. ¿Dónde está especificada la parte de métricas y qué hace?

La instrumentación de métricas está implementada mediante la extensión **`speckit-metricas` v0.3.0** de GitHub Spec Kit (`repository: https://github.com/georaura/speckit-metricas`).

### 4.1 Ubicación de archivos y configuración

- **Definición y documentación de la extensión**:
  - `.specify/extensions/metricas/extension.yml`: manifiesto de comandos (`/speckit.metricas.*`) y hooks automáticos sobre `/speckit.*`.
  - `.specify/extensions/metricas/README.md`: guía completa de funcionamiento, convenciones de commits y cálculo de métricas.
  - `.specify/extensions/metricas/commands/*.md`: prompts de los comandos (`inicializar`, `sesion`, `cerrar`, `pausetask`, `resumetask`, `puntos`, `recolectar`, `calibrar`, `estimar`, `consolidar`, `exportar`).
- **Configuración del proyecto**:
  - `metricas/config.json`: define nombre (`IANuclear`), dominio, metodología (`SDD`), tamaño del equipo (`3` integrantes), `horas_por_persona_mes` (`152`), `costo_hora_humano` (`7` USD/h), `minutos_inactividad_pausa` (`30`), rutas excluidas (`specs/`, `docs/`, `metricas/`, `.specify/`, `MetricasAbner/`, `documentacion_proyecto/`, etc.), extensiones de código y patrón de archivos de prueba.
- **Datos crudos capturados**:
  - `metricas/sesiones/*.csv`: un CSV por cada sesión de trabajo (fase SDD, usuario, horas humanas, herramienta, modelo de IA, nivel de razonamiento, commits `inicio..fin`, LOC de código/pruebas agregadas y eliminadas).
  - `specs/<NNN-funcionalidad>/puntos-tarea.csv`: clasificación por tarea (`tipo`, `complejidad`, `puntos`, `completada`, `origen`, `eliminada`) usada para calcular los **Puntos de Tarea SDD (PTS)**.
- **Scripts de recolección y exportación** (`.specify/extensions/metricas/scripts/powershell/`):
  - `inicializar.ps1`: crea la carpeta `metricas/`, `config.json`, `factores-cocomo.csv` y `sesiones/`.
  - `sesion.ps1`: abre, pausa, reanuda, consulta (`estado`) o cierra sesiones; calcula duración neta descontando pausas e inactividad y extrae del `git diff` las LOC agregadas/eliminadas y los trailers `Causa:` (`requisito`, `defecto`, `refactor`).
  - `puntos.ps1`: calcula y valida los **PTS** de una funcionalidad a partir de `tasks.md` y `puntos-tarea.csv`.
  - `recolectar.ps1`: recorre todas las funcionalidades en `specs/` y todas las sesiones en `metricas/sesiones/`, ejecuta `git log` (agrupando commits por ámbito `(NNN)`) y `git blame HEAD` (calculando LOC sobrevivientes vs desperdicio total), cuenta requisitos (`FR-`), criterios (`SC-`), historias y escenarios, y genera las salidas agregadas.
  - `exportar.ps1`: empaqueta los CSV anonimizados y `proyecto.json` en `metricas/salidas/dataset-<proyecto>-<fecha>.zip`.
- **Salidas generadas en `metricas/salidas/`**:
  - `resumen-funcionalidades.csv`: métricas detalladas por cada funcionalidad (`000-proyecto` y `001`..`017`).
  - `resumen-proyecto.csv`: totales consolidados del proyecto.

### 4.2 Métricas consolidadas del proyecto (`001`–`017`, corte `2026-12-15`)

Todas las cifras provienen de los archivos oficiales generados por `recolectar.ps1`: [`metricas/salidas/resumen-funcionalidades.csv`](../metricas/salidas/resumen-funcionalidades.csv) y [`metricas/salidas/resumen-proyecto.csv`](../metricas/salidas/resumen-proyecto.csv).

#### A. Desglose por funcionalidad (horas, puntos, código y modelos de IA)

| Funcionalidad | H / FR / SC | Tareas (hechas/tot) | PTS (plan+agr) | Sesiones | Horas | PM | Commits | LOC código (agr / sobr / desp) | LOC pruebas (+) | Modelos de IA |
|---|---|---:|---:|---:|---:|---:|---:|---|---:|---|
| `000-proyecto` (transversal) | — | 0 / 0 | 0 | 0 | 0.00 | 0.0000 | 0 | 0 / 615 / 0 | 0 | — |
| `001-preparacion-datos` | 3 / 13 / 8 | 39 / 39 | 103 (82+21) | 10 | 2.75 | 0.0181 | 16 | 629 / 591 / 38 | 1009 | `claude-sonnet-5-5` |
| `002-preprocesamiento-pwr3l` | 3 / 16 / 8 | 38 / 38 | 99 (95+4) | 7 | 1.75 | 0.0115 | 28 | 1086 / 644 / 442 | 1611 | `claude-opus-5-5` |
| `003-normalizacion-paso-muestreo` | 3 / 14 / 6 | 22 / 22 | 48 (48+0) | 6 | 1.50 | 0.0099 | 10 | 266 / 266 / 0 | 376 | `claude-opus-5-5:medium`; `gemini-4-argon:low` |
| `004-division-sin-fuga` | 3 / 15 / 7 | 25 / 25 | 54 (54+0) | 7 | 1.75 | 0.0115 | 17 | 276 / 275 / 1 | 568 | `claude-opus-5-5` |
| `005-clasificador-etapa1` | 3 / 15 / 7 | 35 / 35 | 108 (97+11) | 10 | 2.50 | 0.0164 | 27 | 864 / 864 / 0 | 702 | `claude-opus-5-5` |
| `006-regla-atws` | 3 / 10 / 6 | 25 / 25 | 59 (55+4) | 6 | 1.75 | 0.0115 | 19 | 504 / 504 / 0 | 652 | `claude-opus-5-5` |
| `007-hito1-resultados` | 2 / 9 / 4 | 16 / 16 | 37 (31+6) | 6 | 1.50 | 0.0099 | 15 | 386 / 384 / 2 | 405 | `claude-opus-5-5` |
| `008-tiempo-desde-falla` | 3 / 15 / 7 | 31 / 31 | 86 (73+13) | 9 | 2.50 | 0.0164 | 22 | 857 / 842 / 15 | 835 | `claude-opus-5-5` |
| `009-clasificador-etapa2` | 3 / 15 / 6 | 18 / 18 | 67 (67+0) | 6 | 1.50 | 0.0099 | 9 | 941 / 941 / 0 | 664 | `claude-opus-5-5:low` |
| `010-documentacion-dataset` | 3 / 14 / 5 | 12 / 12 | 25 (25+0) | 6 | 1.50 | 0.0099 | 8 | 0 / 0 / 0 | 165 | `claude-opus-5-5:low` |
| `011-evaluacion-diagnostico` | 4 / 14 / 5 | 12 / 12 | 43 (43+0) | 6 | 1.50 | 0.0099 | 7 | 665 / 665 / 0 | 376 | `claude-opus-5-5:low` |
| `012-busqueda-tamano-fnn` | 3 / 14 / 6 | 31 / 31 | 88 (88+0) | 7 | 2.25 | 0.0148 | 24 | 2053 / 2051 / 2 | 1298 | `claude-opus-5-5` |
| `012-fnn-selu-fisica` | 4 / 14 / 5 | 14 / 14 | 51 (51+0) | 6 | 1.50 | 0.0099 | 24 | 2053 / 2051 / 2 | 1298 | `gemini-4-neon:medium` |
| `013-latencia-extremo-a-extremo` | 1 / 6 / 3 | 15 / 17 | 66 (66+0) | 0 | 0.00 | 0.0000 | 3 | 287 / 219 / 68 | 97 | *(sin sesiones registradas)* |
| `014-mapeo-eop-alertas` | 2 / 5 / 2 | 7 / 11 | 39 (39+0) | 0 | 0.00 | 0.0000 | 1 | 206 / 206 / 0 | 89 | *(sin sesiones registradas)* |
| `015-explicabilidad-shap` | 4 / 19 / 8 | 35 / 35 | 113 (113+0) | 6 | 2.00 | 0.0132 | 23 | 1282 / 1263 / 19 | 1329 | `claude-sonnet-5-5` |
| `016-evaluacion-integrada-fase4` | 5 / 23 / 10 | 29 / 29 | 83 (83+0) | 6 | 1.75 | 0.0115 | 29 | 2215 / 2207 / 8 | 1814 | `claude-sonnet-5-5` |
| `016-explicaciones-contrafacticas` | 4 / 14 / 5 | 14 / 14 | 48 (48+0) | 6 | 1.50 | 0.0099 | 29 | 2215 / 2207 / 8 | 1814 | `gemini-4-neon:high` |
| `017-consola-operador-bilingue` | 4 / 14 / 5 | 14 / 14 | 49 (49+0) | 6 | 1.50 | 0.0099 | 7 | 1104 / 1104 / 0 | 469 | `gemini-4-neon:medium` |
| **Total del proyecto** (`resumen-proyecto.csv`) | **60 / 259 / 113** | **432 / 438** | **1266 (1207+59)** | **116** | **31.00** | **0.2039** | **274** | **14236 / 13641 / 595** | **13461** | **7 variantes de modelos IA** |

> **Notas metodológicas sobre la tabla**:
> - Las horas corresponden al mínimo cuantificado por `speckit-metricas` (`0.25 h` por sesión cerrada) y no se registraron `tokens` ni `costo_usd`; con `costo_hora_humano = 7 USD/h` en `metricas/config.json`, el costo humano acumulado es **`217.00 USD`** (`31.00 h × 7 USD/h`) y el costo de IA registrado es `0.00 USD`.
> - `013-latencia-extremo-a-extremo` y `014-mapeo-eop-alertas` tienen `0` sesiones en `metricas/sesiones/`, por lo que figuran con `0.00 h`.
> - Los pares `012-*` (`012-busqueda-tamano-fnn` y `012-fnn-selu-fisica`) y `016-*` (`016-evaluacion-integrada-fase4` y `016-explicaciones-contrafacticas`) comparten prefijo de commit (`(012)` y `(016)`) en el historial Git; `recolectar.ps1` atribuye sus métricas de Git a ambos directorios en la tabla individual, mientras que `resumen-proyecto.csv` consolida los totales reales del repositorio sin doble conteo de commits ni LOC globales.

#### B. Horas por fase SDD (proyecto completo)

| Fase | Horas registradas (`h`) | % sobre total (`31.00 h`) |
|---|---:|---:|
| `constitucion` | 0.50 | 1.6 % |
| `especificar` | 4.25 | 13.7 % |
| `aclarar` | 4.25 | 13.7 % |
| `planificar` | 4.25 | 13.7 % |
| `tareas` | 4.25 | 13.7 % |
| `analizar` | 6.00 | 19.4 % |
| `implementar` | 7.25 | 23.4 % |
| `gestion` | 0.25 | 0.8 % |
| **Total** *(incl. `0.25 h` retrabajo)* | **31.00** | **100.0 %** |

#### C. Resumen total del proyecto (`resumen-proyecto.csv`, corte `2026-12-15`)

| Medida | Valor |
|---|---|
| **Funcionalidades** | **19** (`001`–`017` con `012` y `016` desdoblados) |
| **Historias / FR / SC / Escenarios** | **60 / 259 / 113 / 206** |
| **Contratos generados** | **30** |
| **Tareas** | **432 de 438 completadas** (`4` pendientes en `014`, `2` en `013`) |
| **Puntos de tarea (PTS)** | **1266** (`1207` de plan + `59` agregados, `0` eliminados) |
| **Código de producción** | **14 236** LOC agregadas; **13 641 sobreviven** en `HEAD` (`615` en `000-proyecto`) |
| **Pruebas automatizadas** | **+13 461** LOC agregadas (`65` eliminadas) |
| **Desperdicio de código** | **595** LOC (**4.18 %**): `64` por requisito, `26` por defecto, `76` sin clasificar, resto código desplazado/no fusionado |
| **Esfuerzo y calendario** | **31.00 h** en **116 sesiones** (**0.2039 persona-mes**); **63 días** (`2026-10-14` a `2026-12-15`, `TDEV = 2.071 meses`) |
| **Costo medido en herramienta** (`7 USD/h`) | **`217.00 USD` humano** + `0.00 USD` IA por token = **`217.00 USD`** |
| **Equipo configurado** | **3** integrantes (`Abner Arboleda`, `cmbonifaz`, `cmacuna7`) |
| **Commits** | **274** |
| **Modelos de IA usados** | `claude-sonnet-5-5`, `claude-opus-5-5`, `claude-opus-5-5:medium`, `claude-opus-5-5:low`, `gemini-4-argon:low`, `gemini-4-neon:medium`, `gemini-4-neon:high` |

#### D. Costos de licencias de IA y estimación orientativa para `013` y `014` (fuera de `speckit-metricas`)

Para preservar la integridad de `ENVIAR-P02.zip` sin inventar registros en `metricas/sesiones/`, las funcionalidades `013` y `014` mantienen `0` sesiones en los CSV oficiales; sin embargo, usando el modelo calibrado (`estimar.ps1`) y las suscripciones reales del equipo se proyectan los valores faltantes:

1. **Estimación orientativa para `013` y `014` con el modelo calibrado (`estimar.ps1`)**:

| Funcionalidad (sin sesiones) | Estimación por `tareas` (mejor modelo, `MMRE 0.1145`) | Estimación por `puntos_tarea` (`MMRE 0.1273`) |
|---|---|---|
| `013-latencia-extremo-a-extremo` (`17 tareas`, `66 PTS`) | `0.011 PM` · **`1.6 h`** (`1.4–1.8 h`) · `0.10 meses` · **`11.22 USD`** | `0.012 PM` · **`1.8 h`** (`1.6–2.0 h`) · `0.12 meses` · **`12.72 USD`** |
| `014-mapeo-eop-alertas` (`11 tareas`, `39 PTS`) | `0.009 PM` · **`1.3 h`** (`1.2–1.5 h`) · `0.08 meses` · **`9.43 USD`** | `0.010 PM` · **`1.5 h`** (`1.3–1.7 h`) · `0.09 meses` · **`10.43 USD`** |
| **Subtotal estimado `013 + 014`** | **`2.9 h` · `20.65 USD`** | **`3.3 h` · `23.15 USD`** |

2. **Licencias de IA del equipo**:
   - `2` licencias de **Claude** × `$20 USD/mes` = `$40.00 USD/mes`
   - `1` licencia de **Antigravity** × `$10 USD/mes` = `$10.00 USD/mes`
   - **Costo mensual de herramientas IA**: **`$50.00 USD/mes`** (`$100.00 USD` acumulados en `2` meses de desarrollo, `oct–dic 2026`).

3. **Resumen financiero proyectado completo (medido + `013/014` + licencias IA)**:

| Concepto | Base `tareas` (`estimar.ps1`) | Base `puntos_tarea` (`estimar.ps1`) |
|---|---:|---:|
| Horas registradas (`001`–`012`, `015`–`017`) | `31.00 h` (`$217.00 USD`) | `31.00 h` (`$217.00 USD`) |
| Horas proyectadas (`013` y `014`) | `+2.90 h` (`$20.65 USD`) | `+3.30 h` (`$23.15 USD`) |
| **Total esfuerzo humano proyectado** | **`33.90 h` (`$237.65 USD`)** | **`34.30 h` (`$240.15 USD`)** |
| **Licencias IA (`2 × Claude $20` + `1 × Antigravity $10`, 2 meses)** | **`$100.00 USD`** | **`$100.00 USD`** |
| **Costo total integral proyectado del proyecto** | **`$337.65 USD`** | **`$340.15 USD`** |

---

## 5. ¿Dónde está especificada la parte de estimación y qué hace?

El módulo de **estimación** toma las métricas históricas recolectadas por funcionalidad (o de múltiples proyectos consolidados) y calibra un modelo empírico tipo **COCOMO II** adaptado a Spec-Driven Development (SDD).

### 5.1 Ubicación de archivos y scripts

- **Tabla base de factores COCOMO II.2000 y multiplicadores SDD**:
  - `.specify/extensions/metricas/datos/cocomo-ii-2000.json`: tabla oficial de pesos para los 5 factores de escala (`PREC`, `FLEX`, `RESL`, `TEAM`, `PMAT`), los 17 multiplicadores de esfuerzo (`RELY`, `DATA`, `CPLX`, `RUSE`, `DOCU`, `TIME`, `STOR`, `PVOL`, `ACAP`, `PCAP`, `PCON`, `APEX`, `PLEX`, `LTEX`, `TOOL`, `SITE`, `SCED`) y los multiplicadores específicos SDD (`AIAS`, `SPMA`, `HWVR`, `NOVT`).
  - `metricas/factores-cocomo.csv`: archivo del proyecto donde se califican los factores de escala en `000-proyecto` y los multiplicadores por funcionalidad.
- **Scripts de calibración y predicción** (`.specify/extensions/metricas/scripts/powershell/`):
  - `calibrar.ps1`: calibra el modelo sobre los datos locales (`metricas/salidas/`) o un repositorio consolidado (`-Datos`).
  - `estimar.ps1`: usa el modelo calibrado (`modelo-estimacion.json`) para predecir esfuerzo (`PM` y horas), duración (`TDEV`) y costo de una nueva funcionalidad o proyecto dado su `-Tamano`, `-Medida` y `-Factores`.
  - `consolidar.ps1`: combina los paquetes `dataset-*.zip` de varios proyectos para calibraciones multi-proyecto.
- **Salidas generadas en `metricas/salidas/`**:
  - `modelo-estimacion.json`: parámetros ajustados (`A`, `E`, `C`, `F`), estadísticas de ajuste por medida de tamaño y `mejor_medida`.
  - `reporte-calibracion.md`: reporte legible con la comparación de modelos, distribución de esfuerzo por fase y tasas de desperdicio.

### 5.2 Qué hace matemáticamente el estimador (`calibrar.ps1` y `estimar.ps1`)

1. **Ajuste de esfuerzo por regresión log-log**:
   $$PM = A \cdot \text{Size}^E \cdot \prod EM_i$$
   Se ajusta una ecuación para **7 medidas de tamaño**: `ksloc` (líneas sobrevivientes / 1000), `requisitos` (`FR-`), `escenarios`, `historias`, `tareas`, `puntos_tarea` finales y `puntos_tarea_plan` iniciales. *(Si hay menos de 3 puntos, `E` se toma de la fórmula estándar `B + 0.01 * sum(SF)`).*
2. **Evaluación y selección automática**:
   Para cada medida calcula **$R^2$**, **MMRE**, **PRED(25)** y **MMRE LOOCV** (validación cruzada dejando uno fuera), compara contra COCOMO II.2000 estándar sobre KSLOC y elige la medida de menor error en LOOCV (`mejor_medida`).
3. **Ajuste de tiempo de calendario y costo**:
   - $TDEV = C \cdot PM^F$ (en meses calendario).
   - $\text{Costo} = PM \cdot \text{horas\_por\_PM} \cdot \text{tarifa\_humano} + \text{costo\_IA\_por\_PM} \cdot PM$.
4. **Estimación de nuevas funcionalidades (`estimar.ps1`)**:
   Aplica la ecuación de la medida solicitada y el producto de multiplicadores (`EM`) ingresados, reportando esfuerzo en PM y horas (con rango orientativo según MMRE), tiempo estimado `TDEV`, costo y el desglose de horas por cada fase SDD (`constitucion`, `especificar`, `aclarar`, `planificar`, `tareas`, `analizar`, `implementar`, `gestion`).

### 5.3 Resultados de la calibración COCOMO II / SDD (corte `2026-12-15T08:09:35`)

Resultados generados por `calibrar.ps1` en [`metricas/salidas/reporte-calibracion.md`](../metricas/salidas/reporte-calibracion.md) y [`metricas/salidas/modelo-estimacion.json`](../metricas/salidas/modelo-estimacion.json) sobre las **17 funcionalidades con sesiones registradas** de `IANuclear` (se excluyen `013` y `014` por no tener sesiones/horas registradas, y `010` en `ksloc` por tener `0` LOC de producción).

#### A. Comparativa de ajuste de esfuerzo ($PM = A \cdot \text{Size}^E \cdot \prod EM_i$)

| Medida | `n` | `A` | `E` | $R^2$ | `MMRE` | `PRED(25)` | `MMRE LOOCV` | Método |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| `ksloc` | 16 | 0.0119 | 0.0158 | 0.0027 | 0.1680 | 0.8125 | 0.1911 | regresión |
| `requisitos` | 17 | 0.007776 | 0.1550 | 0.0230 | 0.1642 | 0.8235 | 0.1830 | regresión |
| `escenarios` | 17 | 0.009357 | 0.0955 | 0.0220 | 0.1621 | 0.8235 | 0.1858 | regresión |
| `historias` | 17 | 0.014022 | -0.1491 | 0.0218 | 0.1682 | 0.7647 | 0.1967 | regresión |
| **`tareas` (mejor)** | **17** | **0.003397** | **0.3999** | **0.6486** | **0.1008** | **0.9412** | **0.1145** | **regresión** |
| `puntos_tarea` | 17 | 0.002460 | 0.3774 | 0.5863 | 0.1106 | 1.0000 | 0.1273 | regresión |
| `puntos_tarea_plan` | 17 | 0.002840 | 0.3465 | 0.4621 | 0.1248 | 0.9412 | 0.1418 | regresión |

- **Comparación frente a COCOMO II.2000 estándar sobre KSLOC**:
  - COCOMO II.2000 estándar: **`MMRE = 274.1821`**, **`PRED(25) = 0`** (sobreestima masivamente porque no refleja el desarrollo asistido por IA).
  - Modelo SDD calibrado con `tareas`: **`MMRE LOOCV = 0.1145`** (11.45 %), `PRED(25) = 0.9412`; con `puntos_tarea`: **`PRED(25) = 1.0000`** (100 % de las funcionalidades quedan dentro del ±25 % de error).

#### B. Tiempo (`TDEV`), costo, distribución por fase y desperdicio

| Parámetro del modelo calibrado | Resultado observado |
|---|---|
| **Ecuación de tiempo** (`n = 17`) | $TDEV = 71.8992 \cdot PM^{1.4365}$ (`R² = 0.0466`, `MMRE = 1.5401`, `PRED(25) = 0.0588`) |
| **Fórmula de costo** | $\text{Costo} = PM \cdot 152\text{ h} \cdot \text{tarifa} + 0 \cdot PM\text{ (IA)}$ |
| **Sobrecarga transversal** | `0` (`000-proyecto / funcionalidades`) |
| **Desperdicio de código** | Total: `0.0338` · Por requisito: `0.0037` · Por defecto: `0.0019` |

| Fase SDD | % de distribución en el modelo |
|---|---:|
| `constitucion` | 1.6 % |
| `especificar` | 13.7 % |
| `aclarar` | 13.7 % |
| `planificar` | 13.7 % |
| `tareas` | 13.7 % |
| `analizar` | 19.4 % |
| `implementar` | 23.4 % |
| `gestion` | 0.8 % |

#### C. Ejemplos de estimación con el modelo calibrado (`estimar.ps1`)

| Ejecución de ejemplo | Esfuerzo estimado | Rango orientativo | Tiempo (`TDEV`) | Costo | Desglose por fase |
|---|---|---|---:|---:|---|
| `-Tamano 49 -Medida puntos_tarea` | `0.011 PM` (**`1.6 h`**) | `1.4 – 1.8 h` | `0.11 meses` | **`11.37 USD`** (`11.37 + 0.00 IA`) | `esp/acl/pla/tar: 0.2 h` c/u · `ana: 0.3 h` · `imp: 0.4 h` |
| `-Tamano 25 -Medida tareas` | `0.012 PM` (**`1.9 h`**) | `1.7 – 2.1 h` | `0.13 meses` | **`13.09 USD`** (`13.09 + 0.00 IA`) | `esp/acl/pla/tar: 0.3 h` c/u · `ana: 0.4 h` · `imp: 0.4 h` |

> **Nota sobre `metricas/factores-cocomo.csv`**: los 5 factores de escala (`PREC`, `FLEX`, `RESL`, `TEAM`, `PMAT`) y los 17 multiplicadores (`RELY..SCED`) de [`metricas/factores-cocomo.csv`](../metricas/factores-cocomo.csv) permanecen sin calificar, por lo que tanto la calibración como las estimaciones mostradas operan en condición nominal ($\prod EM = 1.000$).

---

## 6. Nota sobre `MetricasAbner/`

La carpeta local `MetricasAbner/` (sin rastrear en Git) contiene el material histórico del **Taller 1** (`taller1_spec_kit_Acuna_Arboleda_Bonifaz`, paquete inicial `preparacion_datos` y artefactos Spec Kit `constitution.md`, `spec.md`, `plan.md`, `tasks.md`, `analisis-inicial.md`, `auditoria.md` previos a la integración completa de `IANuclear`). No forma parte de la rama estable `main` ni altera los cálculos de `metricas/`.
