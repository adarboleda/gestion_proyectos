# Research: Consola del operador en español e inglés (`017-consola-operador-bilingue`)

## 1. Arquitectura autosuficiente frente a servidor backend
Siguiendo `build_demo_pwr3l_fase4.py` y `demo_operador_pwr3l_fase4.template.html` de `IA-Nuclear`, la página `consola_operador.html` embebe el JSON precalculado directamente en el HTML (`<script id="console-data" type="application/json">...`) y utiliza **SVG puro** + **Vanilla JS**.
- **Ventajas**:
  - Se abre directamente con doble clic (`file://`) sin instalar Node, Flask ni servidor local.
  - No depende de CDNs externos (fuentes de sistema con respaldo limpio) ni expone credenciales o puertos.
  - Garantiza reproducibilidad exacta: `datos_consola.json` permite validar automáticamente las series y métricas en tests sin navegador.

## 2. Glosario bilingüe técnico nuclear (`traduccion_en_fase5.py`)
De `IA-Nuclear/NuclearPowerPlantAccidentData/pipeline/traduccion_en_fase5.py` adoptamos las reglas terminológicas validadas por la experta nuclear:
- **Mantener en inglés**: *reactor trip* (nunca *shutdown* para referirse al disparo rápido), *scram*, *setpoint* (nunca *threshold*), *latched*, *DNBR*, *PCT*.
- **Consistencia de frases físicas**: tanto los mensajes de interfaz, las descripciones de procedimientos (`E-0`, `E-1`, `ES-1.2`, `FR-S.1`), los nombres de los 27 sensores (`P`, `TAVG`, `THA`, ..., `PWR`), las explicaciones locales (`explicabilidad`) como las narrativas contrafácticas (`contrafacticos`) disponen de versión paralela en español e inglés.

## 3. Eficiencia en generación y tamaño de archivo
- Para cada corrida de prueba (300 pasos), el clasificador de Etapa 1 evalúa las 296 ventanas válidas `t = 4..299` en un **solo batch PyTorch** `(296, 30, 26)` (< 10 ms por corrida).
- Las explicaciones locales (`explicabilidad`) y contrafácticas (`contrafacticos`) se precalculan en los instantes clave (`+10 s`, `+30 s` tras inicio de evento; `t = 60 s` en `NORM`) con respaldo automático por oclusión si SHAP no está instalado, de modo que al reproducir el transitorio en `t`, la consola destaca la explicación vigente en ese tramo de tiempo.
- Las series numéricas se redondean a 2–4 decimales en `datos_consola.json`, logrando un HTML ágil (~250–600 KB para las 13 corridas reales de prueba).
