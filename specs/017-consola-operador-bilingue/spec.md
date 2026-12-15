# Feature Specification: Consola del operador en español e inglés (KAN-35)

**Feature Branch**: `017-consola-operador-bilingue`  
**Created**: 2026-12-14  
**Status**: Draft  
**Jira**: KAN-35 «Consola del operador en español e inglés»  
**Input**: User description: "Consola del operador en español e inglés. Página de demostración con diagnóstico, procedimiento, alertas, curvas de DNBR y PCT y paneles de explicación, con reproducción paso a paso del transitorio y selector de idioma."

---

## Clarifications

### Session 2026-12-14

- Q1: ¿La página de demostración debe requerir servidor web o funcionar de forma autosuficiente?  
  → A1: Es una página HTML5 autosuficiente (`consola_operador.html`) sin servidor ni dependencias externas obligatorias, que funciona abriendo el archivo directamente en el navegador (`file://`) con sus datos precalculados incrustados en JSON, siguiendo `build_demo_pwr3l_fase4.py` de `IA-Nuclear`.
- Q2: ¿Cómo se obtienen el diagnóstico, EOP, alertas, curvas DNBR/PCT y explicaciones sin alterar los módulos existentes?  
  → A2: El constructor `datos.py` reutiliza en modo lectura las APIs públicas de `clasificador_etapa1` (Etapa 1), `clasificador_etapa2` (Etapa 2 opcional cuando Etapa 1 indica `LOCA`), `estimador_termico` (curvas DNBR y PCT), `mapeo_eop` (procedimientos EOP y alertas post-disparo), `explicabilidad` (sensores influyentes con respaldo automático por oclusión si SHAP no está instalado) y `contrafacticos` (contrafácticos de procedimiento hasta `k = 5`).
- Q3: ¿Qué glosario técnico debe respetarse en la versión en inglés (`EN`)?  
  → A3: Se respeta el glosario validado de `traduccion_en_fase5.py`: mantener *reactor trip* (no *shutdown*), *scram*, *setpoint* (no *threshold*) y nombres técnicos de sensores (`P`, `LVPZ`, `LVCR`, `PWNT`, `PWR`, `DNBR`, `PCT`) en ambas lenguas, incluyendo frases explicativas y descripciones EOP completas en español e inglés.
- Q4: ¿Sobre qué corridas se construye la consola?  
  → A4: Exclusivamente sobre las corridas de **prueba** (`corridas["test"]`) definidas en `modelo.json` de Etapa 1 (validadas con `verificar_modelo`), preservando cero fuga de información; todas las referencias de perfiles/medianas salen únicamente de `train`.

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Diagnóstico, procedimiento EOP y alertas sincronizadas paso a paso (Priority: P1)

Un operador o evaluador selecciona una simulación del conjunto de prueba de PWR 3L y reproduce el transitorio segundo a segundo (`t = 0..299 s`) con controles de reproducción (`Reproducir/Pausar`, `−1 s`, `+1 s`, `Reiniciar`, selector de velocidad y barra deslizante). En cada segundo ve actualizados en tiempo real el diagnóstico de la Etapa 1 (con probabilidades softmax y abstención `INCIERTO`), la rama de la Etapa 2 cuando aplica, el indicador ATWS, el procedimiento EOP recomendado y las alertas térmicas activas solo después de la demanda de disparo.

**Why this priority**: Es la vista central del sistema consultivo en sala de control: permite seguir exactamente qué habría visto el operador en cada segundo del accidente.

**Independent Test**: Generar la consola sobre datos sintéticos o reales y verificar que incluye el estado temporal por segundo, el mapeo EOP determinista, las alertas calculadas solo desde el disparo, los controles paso a paso y el banner consultivo permanente.

**Acceptance Scenarios**:
1. **Given** una corrida de prueba en `t = 0..299 s`, **When** el operador avanza segundo a segundo o presiona Reproducir, **Then** el diagnóstico, las probabilidades, el procedimiento EOP y las alertas activas se sincronizan exactamente con el instante `t`.
2. **Given** una corrida con familia `LOCA`, **When** se muestra el diagnóstico en `t`, **Then** el panel EOP recomienda `E-1, ES-1.2` junto con la sub-clasificación de Etapa 2 (`LOCA` rama caliente / `LOCAC` rama fría / `UNCERTAIN`), y cuando la regla detecta ATWS muestra `FR-S.1`.
3. **Given** cualquier pantalla de la consola, **When** se visualiza, **Then** muestra de forma visible el aviso consultivo permanente (Principio I) y aclara que los umbrales EOP y alertas son propuestas pendientes de validación.

---

### User Story 2 - Curvas interactivas de DNBR y PCT (estimado FNN-SELU vs simulador) (Priority: P1)

El operador visualiza en la misma pantalla las curvas temporales de **DNBR(t)** y **PCT(t)** (`TPCT`) generadas por el estimador térmico FNN-SELU (`estimador_termico`), contrastadas con la traza del simulador, con líneas horizontales de referencia para los límites indicativos (`DNBR < 1.30`, `PCT > 1204 °C`) y un cursor vertical sincronizado con el segundo actual `t`.

**Why this priority**: Permite inspeccionar en tiempo real si los márgenes térmicos se acercan a zonas críticas sin esperar al simulador completo y verificar visualmente las alertas térmicas.

**Independent Test**: Comprobar que `datos_consola.json` y el SVG de la página HTML contienen las series completas `dnbr_est`, `dnbr_real`, `pct_est`, `pct_real` y las señales de contexto (`P`, `LVPZ`, `PWNT`), y que el script dibuja las curvas y mueve el marcador temporal con `t`.

**Acceptance Scenarios**:
1. **Given** el estimador térmico FNN-SELU cargado, **When** se construye la consola, **Then** cada corrida incluye las series segundo a segundo de DNBR y PCT estimados y reales con 0 valores negativos de DNBR.
2. **Given** el reproductor en el instante `t`, **When** cambia `t`, **Then** la consola actualiza los valores numéricos instantáneos y el cursor vertical sobre los gráficos SVG.

---

### User Story 3 - Paneles de explicación local y contrafáctica (Priority: P1)

Junto al diagnóstico y las curvas térmicas, la consola presenta dos paneles de explicabilidad para el operador:
1. **Sensores influyentes (explicación local)**: muestra los sensores que más contribuyen al diagnóstico en los instantes clave (con barras de aporte y frases en unidades físicas reales del catálogo), usando SHAP con respaldo automático por oclusión.
2. **Explicación contrafáctica**: indica qué variables tendrían que cambiar y en qué magnitud física (incluyendo combinaciones de más de 2 variables) para que el sistema recomendara otro procedimiento EOP.

**Why this priority**: Sin explicabilidad y contrafácticos visibles, el operador no puede auditar el porqué de la recomendación ni qué tendría que cambiar para revertirla.

**Independent Test**: Verificar que cada corrida de prueba contiene sus explicaciones locales (`explicabilidad`) y contrafácticas (`contrafacticos`) en los instantes evaluados y que el HTML las renderiza en ambos idiomas.

**Acceptance Scenarios**:
1. **Given** una corrida en el instante evaluado, **When** el operador observa el panel de explicación local, **Then** ve los hasta 3 sensores más influyentes, su aporte numérico y su frase explicativa en español o inglés.
2. **Given** el panel contrafáctico, **When** existe contrafactual encontrado, **Then** muestra los cambios físicos requeridos (`k` variables, porcentaje `α` y nuevo procedimiento EOP) o declara honestamente si no hay cambio simple o solo paso a abstención.

---

### User Story 4 - Selector de idioma ES / EN y página autosuficiente `construir-consola` (Priority: P1)

El usuario puede alternar instantáneamente toda la consola entre **Español (`ES`)** e **Inglés (`EN`)** sin recargar ni perder el instante `t` ni la corrida seleccionada, empleando un glosario técnico nuclear consistente (*reactor trip*, *scram*, *setpoint*). Además, el equipo puede regenerar toda la demostración offline con un solo comando `construir-consola`.

**Why this priority**: Es requisito explícito del entregable KAN-35: consola bilingüe Español/Inglés autocontenida y reproducible.

**Independent Test**: Comprobar paridad 100 % entre las claves de traducción ES y EN, presencia de los términos del glosario nuclear en inglés, validez del JSON incrustado en el HTML y código de salida `0` de `construir-consola`.

**Acceptance Scenarios**:
1. **Given** el selector de idioma en la barra superior, **When** el usuario cambia entre `ES` y `EN`, **Then** se traducen al instante títulos, botones, etiquetas de diagnóstico, descripciones de procedimientos EOP, alertas, paneles de explicación y el aviso consultivo, conservando la corrida y el segundo `t` actuales.
2. **Given** los modelos entrenados y datos PWR 3L, **When** se ejecuta `construir-consola`, **Then** publica atómicamente `consola_operador.html` (autocontenida, sin servidor) y `datos_consola.json`.

---

### Edge Cases

- Si `shap` no está instalado o falla, el generador aplica automáticamente el método de respaldo por oclusión (`explicabilidad`) y lo declara visiblemente en el panel.
- Si `modelos/etapa2` no se proporciona o una corrida no es `LOCA`, el campo de Etapa 2 muestra `NO APLICA` / `NOT APPLICABLE` sin error.
- Si los datos embebidos contienen secuencias `</` o caracteres especiales en textos, se escapan (`<\/`) al inyectar el JSON en `<script>` para evitar cualquier ruptura de sintaxis HTML/JS.
- Si una corrida carece de alertas térmicas (`NORM` o sin cruce de umbral), el panel de alertas indica claramente «Sin alertas térmicas activas» / «No active thermal alerts».
- Si faltan datos de origen o `modelos/etapa1` o `modelos/estimador_termico`, la CLI termina con código `1` (o `3` si falta PyTorch) sin dejar archivos parciales.

---

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: El sistema MUST generar una página HTML autosuficiente (`consola_operador.html`) que funcione offline en el navegador sin requerir servidor web ni conexión de red obligatoria, junto con `datos_consola.json`.
- **FR-002**: La consola MUST mostrar el diagnóstico segundo a segundo (`t = 0..T-1`) del clasificador de Etapa 1 (familia, probabilidades y abstención `INCIERTO`), la rama de Etapa 2 (cuando aplique) y el estado ATWS.
- **FR-003**: La consola MUST mostrar el procedimiento EOP recomendado según `mapeo_eop.mapeo.procedimiento` y declarar visiblemente que es consultivo y pendiente de validación.
- **FR-004**: La consola MUST mostrar las alertas térmicas de `DNBR` y `PCT` evaluadas exclusivamente después del disparo (`t >= t_disparo`), indicando alertas activas en `t` y el historial acumulado hasta `t`.
- **FR-005**: La consola MUST graficar mediante SVG interactivo las curvas temporales de `DNBR(t)` y `PCT(t)` (estimado FNN-SELU vs simulador), con líneas de referencia y cursor sincronizado en el instante `t`.
- **FR-006**: La consola MUST incluir un panel de explicación local (sensores influyentes con aporte y frases físicas) reutilizando `explicabilidad` (con respaldo automático por oclusión).
- **FR-007**: La consola MUST incluir un panel de explicaciones contrafácticas reutilizando `contrafacticos` (`k = 1..max_variables`) mostrando qué variables y magnitudes cambian la recomendación de procedimiento.
- **FR-008**: La consola MUST proveer controles de reproducción paso a paso del transitorio: `Reproducir/Pausar`, `−1 s`, `+1 s`, `Reiniciar`, selector de velocidad (`×1`, `×2`, `×5`, `×10`) y barra deslizante (`scrubber`).
- **FR-009**: La consola MUST proveer un selector de idioma `ES / EN` en vivo con paridad completa de claves, traduciendo toda la interfaz, procedimientos EOP, nombres de sensores, explicaciones y avisos respetando el glosario técnico nuclear (*reactor trip*, *scram*, *setpoint*).
- **FR-010**: La consola MUST exhibir permanentemente el aviso consultivo (Principio I) en español e inglés.
- **FR-011**: Todos los cálculos embebidos MUST respetar estrictamente el conjunto de prueba sin fuga de datos (perfiles y referencias solo de `train`, validados con `verificar_modelo`).
- **FR-012**: El sistema MUST exponer el comando `construir-consola` con publicación atómica y códigos de salida `0`, `1` y `3`.
- **FR-013**: El sistema MUST ser determinista al regenerarse con los mismos modelos y semilla (salvo marcas opcionales de compilación).
- **FR-014**: El sistema MUST contar con pruebas unitarias y de integración en `tests/consola_operador/` sin modificar ningún paquete existente en `src/`.

### Key Entities

- **Diccionario Bilingüe (`i18n`)**: Mapa simétrico `es` / `en` de textos de interfaz, procedimientos EOP, familias y catálogo de sensores.
- **Caso de Simulación**: Registro temporal completo de una corrida de prueba (`diagnostico`, `etapa2`, `atws`, `procedimientos`, `alertas`, `dnbr`, `pct`, `senales`, `explicacion_local`, `contrafactico`).
- **Consola HTML Autosuficiente**: Documento único HTML5 + CSS + SVG + JS con los datos incrustados de forma segura.

---

## Success Criteria *(mandatory)*

- **SC-001**: `consola_operador.html` se genera en formato autocontenido con diagnóstico, EOP, alertas, curvas DNBR/PCT, explicación local, explicación contrafáctica, controles paso a paso y selector ES/EN.
- **SC-002**: El 100 % de las claves del diccionario de interfaz existen tanto en `es` como en `en`, y todas las descripciones EOP y sensores tienen su contraparte en ambos idiomas.
- **SC-003**: Cero fuga de datos (validado por `verificar_modelo` y reutilización exclusiva de `test`).
- **SC-004**: Dos ejecuciones de `construir-consola` producen el mismo `datos_consola.json`.
- **SC-005**: La generación completa sobre PWR 3L real termina en menos de 2 minutos en CPU y sin modificar ningún archivo en otros paquetes de `src/`.
