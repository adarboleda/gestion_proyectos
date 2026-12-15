# Auditoría de Convergencia: Consola del Operador Bilingüe ES/EN (`017-consola-operador-bilingue`)

**Fecha**: 2026-12-14  
**Rama**: `017-consola-operador-bilingue`  
**Veredicto**: `converged`

---

## 1. Verificación de Alcance y Constitución

- **Restricción estricta de módulo**: se implementó únicamente el paquete `src/consola_operador/` y sus pruebas `tests/consola_operador/`, más la entrada `construir-consola` en `pyproject.toml`, la exclusión `resultados_consola/` en `.gitignore` y la sección documental en `README.md`.
- **Cero modificaciones a paquetes previos en `src/`**: `git diff --name-only main -- src/` sin cambios sobre paquetes existentes.
- **Principios constitucionales**:
  - **I. IA estrictamente consultiva**: aviso permanente en español e inglés (`aviso.es`, `aviso.en`), sin cierre automático ni automatización de procedimientos.
  - **II. Cero fuga de datos**: validado mediante `verificar_modelo` y consumo exclusivo del conjunto `test` de Etapa 1 (`13` corridas).
  - **III. Causalidad estricta**: explicaciones locales, contrafácticas, probabilidades y alertas filtradas estrictamente por segundo `t >= t_disparo`.
  - **IV. Honestidad y procedencia PWR 3L**: conservación de `INCIERTO` / `UNCERTAIN`, declaración explícita `metodo_explicabilidad: oclusion` cuando `shap` no está instalado y cero mutación del dataset origen (hash SHA-256 verificado antes y después).

---

## 2. Cobertura de Requisitos y Criterios de Éxito

| ID | Descripción breve | Evidencia | Estado |
|----|-------------------|-----------|--------|
| `FR-001` | HTML5 autosuficiente offline (`consola_operador.html`) + `datos_consola.json` | `plantilla.py`, `cli.py`, `test_plantilla_html.py`, `test_consola_cli.py` | Cubierto |
| `FR-002` | Diagnóstico segundo a segundo (Etapa 1, Etapa 2 opcional, ATWS) | `datos.py`, `test_datos_consola.py` | Cubierto |
| `FR-003` | Procedimiento EOP (`mapeo_eop`) y naturaleza consultiva | `datos.py`, `traducciones.py` (`EOP_I18N`), `plantilla.py` | Cubierto |
| `FR-004` | Alertas térmicas `DNBR`/`PCT` evaluadas solo para `t >= t_disparo` | `datos.py`, `test_datos_consola.py`, `plantilla.py` | Cubierto |
| `FR-005` | Curvas SVG interactivas `DNBR(t)` y `PCT(t)` (estimador vs simulador + cursor `t`) | `plantilla.py`, `test_plantilla_html.py` | Cubierto |
| `FR-006` | Panel de explicación local reutilizando `explicabilidad` (respaldo oclusión) | `datos.py`, `traducciones.py`, `test_datos_consola.py` | Cubierto |
| `FR-007` | Panel de explicaciones contrafácticas reutilizando `contrafacticos` (`k=1..max`) | `datos.py`, `traducciones.py`, `test_datos_consola.py` | Cubierto |
| `FR-008` | Reproducción paso a paso (`Play/Pause`, `-1 s`, `+1 s`, `Reset`, velocidad, scrubber) | `plantilla.py`, `test_plantilla_html.py` | Cubierto |
| `FR-009` | Selector de idioma `ES / EN` en vivo y glosario técnico nuclear | `traducciones.py`, `plantilla.py`, `test_traducciones.py` | Cubierto |
| `FR-010` | Aviso consultivo permanente en español e inglés | `traducciones.py`, `plantilla.py`, `test_traducciones.py` | Cubierto |
| `FR-011` | Cero fuga de datos (perfiles y referencias solo de `train`) | `datos.py`, `test_datos_consola.py` | Cubierto |
| `FR-012` | CLI `construir-consola` con publicación atómica y códigos `0`, `1`, `3` | `cli.py`, `test_consola_cli.py` | Cubierto |
| `FR-013` | Determinismo en `datos_consola.json` con la misma semilla y modelos | `test_consola_cli.py` | Cubierto |
| `FR-014` | Pruebas unitarias y de integración en `tests/consola_operador/` sin editar otro `src/` | `tests/consola_operador/*`, `git diff --name-only main -- src/` | Cubierto |
| `SC-001` | Consola HTML autocontenida con todos los paneles y controles | `resultados_consola/consola_operador.html` (`492.8 KB`) | Verificado |
| `SC-002` | Paridad 100 % de claves `es`/`en`, EOP y sensores | `test_traducciones.py`, `test_consola_real.py` | Verificado |
| `SC-003` | Cero fuga de datos validado por `verificar_modelo` | `test_datos_consola.py` | Verificado |
| `SC-004` | Determinismo byte-a-byte de `datos_consola.json` | `test_consola_cli.py` | Verificado |
| `SC-005` | Ejecución sobre PWR 3L real < 2 min en CPU sin tocar paquetes previos | Ejecución CLI real (`< 15 s`), `git diff` vacío | Verificado |

---

## 3. Resultados Reales Observados (Dataset PWR 3L)

Comando ejecutado:

```powershell
.venv\Scripts\construir-consola.exe --origen "C:\Users\Administrador\Desktop\Nuecleare\IA-Nuclear\PWR 3L" --etapa1 modelos\etapa1 --etapa2 modelos\etapa2 --estimador modelos\estimador_termico --salida resultados_consola
```

- **Corridas procesadas (`test`)**: `13` (`R103`, `R104`, `R19`, `R29`, `R33`, `R36`, `R40`, `R44`, `R46`, `R83`, `R88`, `R95`, `R96`)
- **Tamaño de `consola_operador.html`**: `492.8 KB` (HTML5 + CSS + JS + SVG + JSON embebido, sin red)
- **Etapa 2 disponible**: `True` (`modelos\etapa2`)
- **Método de explicabilidad aplicado**: `oclusion`
- **Explicaciones locales y contrafácticas generadas**: `23` instantes (`+10 s` y `+30 s` en eventos; `t = 60 s` en `NORM`), **`23/23` contrafácticos encontrados** (`max_variables = 4`)
- **Alertas térmicas post-disparo en el conjunto de prueba**: `0` (umbrales configurados: `DNBR < 1.3`, `PCT > 1204.0 °C`)

---

## 4. Evidencia de Pruebas

1. **Suite específica `consola_operador` con dataset real (`IANUCLEAR_DATOS`)**:
   - Comando: `$env:IANUCLEAR_DATOS="C:\Users\Administrador\Desktop\Nuecleare\IA-Nuclear"; .venv\Scripts\python.exe -m pytest tests\consola_operador -v`
   - Resultado: **`10 passed in 8.60s`** (0 fallos, 0 omitidas).
2. **Suite completa del repositorio (en sandbox sin directorio externo `../IA-Nuclear`)**:
   - Comando: `.venv\Scripts\python.exe -m pytest tests -q`
   - Resultado: **`670 passed, 42 skipped in 137.72s`** (0 fallos; las 42 omitidas corresponden a pruebas dependientes del dataset externo fuera del sandbox).
3. **Conteo de puntos (`puntos.ps1`)**:
   - `T001`–`T014` completadas: **`49 PTS`** (`plan 49, agregados 0, eliminados 0`).
