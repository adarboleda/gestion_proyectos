# Entregables: `[KAN-35]` Consola del Operador en Español e Inglés (`017-consola-operador-bilingue`)

**Rama Git**: `017-consola-operador-bilingue` (commits locales únicamente; **sin `git push` ni `git merge main`** a la espera de revisión y luz verde)  
**Fecha**: 2026-12-14  
**Veredicto Spec Kit**: `converged` ([auditoria.md](specs/017-consola-operador-bilingue/auditoria.md))

---

## 1. Alcance Estricto

- Implementación limitada exclusivamente a la funcionalidad `017-consola-operador-bilingue` (`src/consola_operador/`, `tests/consola_operador/`, entrada CLI `construir-consola` en `pyproject.toml`, exclusión `resultados_consola/` en `.gitignore` y documentación en `README.md`).
- **Cero modificaciones** a los paquetes previos bajo `src/` (`git diff --name-only main -- src/` sin cambios sobre módulos existentes).
- **Cero mutación** del dataset origen `C:\Users\Administrador\Desktop\Nuecleare\IA-Nuclear\PWR 3L` (integridad verificada mediante SHA-256 en `test_consola_real.py`).

---

## 2. Arquitectura y Artefactos Implementados

| Archivo | Propósito |
|---------|-----------|
| `src/consola_operador/__init__.py` | Metadatos del paquete y exportación pública |
| `src/consola_operador/__main__.py` | Ejecución vía `python -m consola_operador` |
| `src/consola_operador/config.py` | Constantes compartidas (`UMBRAL_DNBR_ALERTA = 1.3`, `UMBRAL_PCT_ALERTA = 1204.0`, `ARTEFACTOS`) |
| `src/consola_operador/traducciones.py` | Diccionario bilingüe simétrico `TEXTOS` (`es`/`en`), descripciones EOP (`EOP_I18N`), sensores `SENSORES_EN` y traducción de explicaciones locales/contrafácticas con glosario nuclear (*reactor trip*, *scram*, *setpoint*) |
| `src/consola_operador/datos.py` | Integración sin fuga de datos (`verificar_modelo`, conjunto `test` de Etapa 1): diagnóstico Etapa 1, Etapa 2 opcional, ATWS, procedimiento EOP, alertas térmicas post-disparo (`t >= t_disparo`), curvas `DNBR(t)` y `PCT(t)` (`estimador_termico` vs simulador), explicaciones locales (`explicabilidad`) y contrafácticas (`contrafacticos`) |
| `src/consola_operador/plantilla.py` | Generador de `consola_operador.html` autosuficiente (HTML5 + CSS oscuro de sala de control + SVG dinámico + JS sin dependencias externas), reproductor paso a paso (`Play/Pause`, `-1 s`, `+1 s`, `Reset`, velocidad, scrubber), selector en vivo `ES / EN` y escape seguro de JSON embebido (`<\/`) |
| `src/consola_operador/cli.py` | CLI `construir-consola` con publicación atómica de `consola_operador.html` y `datos_consola.json` y códigos de salida `0`, `1` y `3` |
| `tests/consola_operador/` | Suite de 10 pruebas (`conftest.py`, `test_traducciones.py`, `test_datos_consola.py`, `test_plantilla_html.py`, `test_consola_cli.py`, `test_consola_real.py`) |

---

## 3. Resultados Reales Observados (`PWR 3L`)

Ejecución de:

```powershell
.venv\Scripts\construir-consola.exe --origen "C:\Users\Administrador\Desktop\Nuecleare\IA-Nuclear\PWR 3L" --etapa1 modelos\etapa1 --etapa2 modelos\etapa2 --estimador modelos\estimador_termico --salida resultados_consola
```

- **Artefactos generados** (en `resultados_consola/`, excluido de Git):
  - `consola_operador.html`: **`492.8 KB`** autocontenido (offline).
  - `datos_consola.json`: JSON sincronizado por segundo (`t = 0..299 s`).
- **Corridas de prueba (`test`) procesadas**: **`13`** (`R103`, `R104`, `R19`, `R29`, `R33`, `R36`, `R40`, `R44`, `R46`, `R83`, `R88`, `R95`, `R96`).
- **Etapa 2**: activa (`etapa2_disponible = true`).
- **Explicabilidad local aplicada**: **`oclusion`** (respaldo automático al no estar instalado `shap`).
- **Paneles de explicación generados**: **`23`** instantes (`+10 s` y `+30 s` en eventos; `t = 60 s` en `NORM`), **`23/23` explicaciones contrafácticas encontradas** (`max_variables = 4`).
- **Alertas térmicas post-disparo detectadas**: **`0`** en las 13 corridas de prueba (umbrales: `DNBR < 1.3`, `PCT > 1204.0 °C`, evaluados exclusivamente para `t >= t_disparo`).

---

## 4. Verificación con Pruebas

- **Suite específica con dataset real (`IANUCLEAR_DATOS="C:\Users\Administrador\Desktop\Nuecleare\IA-Nuclear"`)**:
  - `.venv\Scripts\python.exe -m pytest tests\consola_operador -v` → **`10 passed in 8.60s`** (0 fallos, 0 omitidas).
- **Suite completa del repositorio (en sandbox sin directorio externo `../IA-Nuclear`)**:
  - `.venv\Scripts\python.exe -m pytest tests -q` → **`670 passed, 42 skipped in 137.72s`** (0 fallos; las 42 omitidas corresponden a pruebas dependientes del dataset externo fuera del sandbox).

---

## 5. Flujo Spec Kit y Artefactos

| Fase Spec Kit | Artefacto(s) | Commit | Estado |
|---------------|--------------|--------|--------|
| Especificar | `specs/017-consola-operador-bilingue/spec.md`, `checklists/requirements.md` | `26b9c8b` | Completada |
| Aclarar | `specs/017-consola-operador-bilingue/spec.md` (`## Clarifications`) | `7ee1966` | Completada |
| Planificar | `plan.md`, `research.md`, `data-model.md`, `quickstart.md`, `contracts/{cli,salidas}.md` | `e24fea8` | Completada |
| Tareas y Puntos | `tasks.md` (`T001`–`T014`), `puntos-tarea.csv` (`49 PTS`) | `e816644` | Completada |
| Analizar | `specs/017-consola-operador-bilingue/analisis-inicial.md` | `64b6e44` | Completada |
| Implementar y Converger | `src/consola_operador/*`, `tests/consola_operador/*`, `README.md`, `auditoria.md` | `0b4b4ae` | Completada (`converged`) |

---

## 6. Métricas SDD Registradas

| Sesión CSV | Fase | Horas | Commits | LOC Código (`+/-`) | LOC Pruebas (`+/-`) | Desperdicio |
|------------|------|-------|---------|--------------------|---------------------|-------------|
| `20261214-1918-especificar-da80.csv` | `especificar` | 0.25 | 1 | `+0 / -0` | `+0 / -0` | 0 |
| `20261214-1918-aclarar-b531.csv` | `aclarar` | 0.25 | 1 | `+0 / -0` | `+0 / -0` | 0 |
| `20261214-1919-planificar-53e3.csv` | `planificar` | 0.25 | 1 | `+0 / -0` | `+0 / -0` | 0 |
| `20261214-1920-tareas-e3a0.csv` | `tareas` | 0.25 | 1 | `+0 / -0` | `+0 / -0` | 0 |
| `20261214-1921-analizar-76d7.csv` | `analizar` | 0.25 | 1 | `+0 / -0` | `+0 / -0` | 0 |
| `20261214-1922-implementar-a855.csv` | `implementar` | 0.25 | 1 | `+1104 / -0` | `+469 / -0` | 0 |

- **Totales recolectados (`recolectar.ps1`) para `017-consola-operador-bilingue`**: `14` requisitos funcionales, `14` tareas completadas, `49` puntos de tarea, `1104` LOC agregadas, `1104` LOC sobrevivientes, `0` LOC de desperdicio.
- **Proyecto completo tras calibración (`calibrar.ps1`, `n = 16`)**: `0.1924 PM`, `2.038 meses`, `12376` líneas entregadas; estimación (`estimar.ps1 -Tamano 49 -Medida puntos_tarea`): `0.011 PM` (`1.6 h`, rango orientativo `1.4 - 1.8 h`).

---

## 7. Próximo Paso (Pendiente de Confirmación)

Todo el trabajo quedó confirmado localmente en la rama `017-consola-operador-bilingue`. Cuando des luz verde tras revisar los resultados y la consola en `resultados_consola/consola_operador.html`, se realizará `git push` de la rama y `git merge` hacia `main`.
