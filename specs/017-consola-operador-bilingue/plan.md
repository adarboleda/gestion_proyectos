# Implementation Plan: Consola del operador en español e inglés (KAN-35)

**Branch**: `017-consola-operador-bilingue` | **Fecha**: 2026-12-14 | **Spec**: [spec.md](spec.md)

---

## 1. Technical Context & Approach

Se implementa el paquete `src/consola_operador/` para construir una **consola HTML5 autosuficiente en español e inglés** (`consola_operador.html` + `datos_consola.json`) inspirada en `build_demo_pwr3l_fase4.py`, `demo_operador_pwr3l_fase4.template.html` y `traduccion_en_fase5.py` de `IA-Nuclear`, integrando las capacidades ya desarrolladas en este repositorio:

- **Diagnóstico paso a paso (`datos.py`)**:
  - Inferencia vectorizada por lote sobre los 300 s de cada corrida de prueba de **Etapa 1** (`clasificador_etapa1`, umbral `0.80`), más rama **Etapa 2** (`clasificador_etapa2`, opcional si el modelo existe y Etapa 1 predice `LOCA`) y estado **ATWS** (`regla_atws` / `evaluacion.csv` cuando esté presente, o indicador de clase).
  - **Procedimiento EOP y alertas térmicas (`mapeo_eop`)**: calcula por segundo el procedimiento recomendado (`E-1`, `ES-1.2`, `E-0`, `FR-S.1`, `NORM`, `INCIERTO`) y las alertas de `DNBR < 1.30` / `PCT > 1204 °C` únicamente desde `t >= t_disparo`.
  - **Curvas DNBR y PCT (`estimador_termico`)**: ejecuta `EstimadorTermico.estimar` para obtener `dnbr_est` y `pct_est`, junto con la referencia del simulador (`dnbr_real`, `pct_real`) y señales clave (`P`, `LVPZ`, `PWNT`).
  - **Paneles de explicación bilingües**: calcula en instantes clave (`+10 s`, `+30 s` para eventos; `t = 60 s` para `NORM`) tanto la **explicación local** (`explicabilidad`, con respaldo automático por oclusión si SHAP no está instalado) como la **explicación contrafáctica** (`contrafacticos`, hasta `k = 5`), generando textos estructurados en **español e inglés**.
- **Motor visual y traducciones (`traducciones.py`, `plantilla.py`)**:
  - Diccionario completo `TEXTOS["es"]` / `TEXTOS["en"]` con paridad exacta de claves y glosario técnico nuclear (*reactor trip*, *scram*, *setpoint*).
  - Interfaz oscura de sala de control con selector de corrida, reproductor temporal (`Reproducir/Pausar`, `−1 s`, `+1 s`, `Reiniciar`, `×1/×2/×5/×10`, barra deslizante), selector `ES / EN` en vivo, gráficos SVG nativos de `DNBR(t)` y `PCT(t)` con cursor sincronizado, panel EOP, alertas y paneles de explicabilidad.
- **CLI (`cli.py`)**: comando `construir-consola` con publicación atómica y códigos `0`, `1`, `3`.
- **Alcance estricto**: 0 cambios en otros paquetes de `src/`.

### Constitution Check (Constitución v2.0.0)

| Principio | Estado | Justificación |
|---|---|---|
| I. IA estrictamente consultiva | CUMPLE | Banner consultivo permanente en ES y EN en la barra superior; las salidas declaran que el operador valida y decide. |
| II. Cero fuga de datos y causalidad | CUMPLE | Consola exhibe exclusivamente corridas de prueba; medianas de oclusión y perfiles contrafácticos provienen solo de `train` (`verificar_modelo`). |
| III. Honestidad y reproducibilidad | CUMPLE | Los datos JSON son deterministas, se reportan abstenciones e incertidumbres y los límites EOP/alertas se marcan explícitamente como propuestos. |
| IV. Procedencia de datos | CUMPLE | Opera exclusivamente en solo lectura sobre PWR 3L sin mezclar NPPAD. |
| V. Alcance acotado a LOCA y ATWS | CUMPLE | Muestra las curvas DNBR/PCT junto con el aviso de que no reemplaza el cálculo del simulador ni las lógicas de protección. |

---

## 2. Architecture & File Structure

```text
src/consola_operador/
├── __init__.py
├── __main__.py
├── config.py        # Rutas por defecto, límites EOP, velocidades de reproducción y avisos
├── traducciones.py  # Diccionario ES/EN completo, EOP_I18N, SENSORES_EN y formateo bilingüe de explicaciones
├── datos.py         # Generación estructurada de datos por corrida de prueba (sin fuga)
├── plantilla.py     # Renderizado HTML5 + CSS + SVG interactivo + JS autosuficiente
└── cli.py           # CLI `construir-consola` con publicación atómica y códigos 0/1/3

tests/consola_operador/
├── conftest.py
├── test_traducciones.py
├── test_datos_consola.py
├── test_plantilla_html.py
├── test_consola_cli.py
└── test_consola_real.py
```
