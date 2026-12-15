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
  - `metricas/config.json`: define nombre (`IANuclear`), dominio, metodología (`SDD`), tamaño del equipo (`1`), `horas_por_persona_mes` (`152`), `costo_hora_humano` (`0`), `minutos_inactividad_pausa` (`30`), rutas excluidas (`specs/`, `docs/`, `metricas/`, `.specify/`, etc.), extensiones de código y patrón de archivos de prueba.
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

---

## 6. Nota sobre `MetricasAbner/`

La carpeta local `MetricasAbner/` (sin rastrear en Git) contiene el material histórico del **Taller 1** (`taller1_spec_kit_Acuna_Arboleda_Bonifaz`, paquete inicial `preparacion_datos` y artefactos Spec Kit `constitution.md`, `spec.md`, `plan.md`, `tasks.md`, `analisis-inicial.md`, `auditoria.md` previos a la integración completa de `IANuclear`). No forma parte de la rama estable `main` ni altera los cálculos de `metricas/`.
