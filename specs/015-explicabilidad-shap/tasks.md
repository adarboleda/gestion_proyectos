# Tasks: Explicabilidad local con SHAP y respaldo por oclusión (PWR 3L)

**Input**: Documentos de diseño en `/specs/015-explicabilidad-shap/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (`cli.md`, `salidas.md`), quickstart.md

**Tests**: Solicitados (constitución): en cada historia las pruebas se escriben antes del código y se comprueba que fallan.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: archivos distintos, sin dependencias pendientes · **[Story]**: US1, US2, US3, US4
- Código en `src/explicabilidad/`; pruebas en `tests/explicabilidad/unit/` y `tests/explicabilidad/integration/`
- No se modifican `clasificador_etapa1`, `clasificador_etapa2` ni `preparacion_pwr3l`: solo se importan
- Commits `test(015)`/`feat(015)`/`docs(015)`; trailer `Causa:` si se elimina o reescribe código
- Pruebas con SHAP: `pytest.importorskip("shap")`; con modelos: `pytest.importorskip("torch")`

---

## Phase 1: Setup

- [X] T001 Añadir a `pyproject.toml` el extra `explicabilidad = ["shap>=0.45"]`, el guion `explicar-diagnostico = "explicabilidad.cli:main"` y 015 en la descripción, y `resultados_explicabilidad/` al `.gitignore`; reinstalar en modo editable con los extras `modelo` y `explicabilidad`
- [X] T002 [P] Crear `src/explicabilidad/__init__.py`, `src/explicabilidad/__main__.py` y las carpetas `tests/explicabilidad/unit/` y `tests/explicabilidad/integration/`

---

## Phase 2: Foundational (catálogo, referencia, juego de atribución y los dos métodos)

- [X] T003 Crear `src/explicabilidad/config.py`: `K_SENSORES = {"etapa1": 3, "etapa2": 1}`, `NSAMPLES = 2048`, `SORTEOS_AZAR = 20`, `SEMILLA = 42`, `INSTANTES_S = (10, 30)`, `INSTANTE_NORM_S = 60`, `RUIDO_MULT = 3`, `APORTE_MIN = 0.01`, `TOL_ADITIVIDAD = 1e-6`, `SALIDA_POR_DEFECTO = "resultados_explicabilidad"`, `ARTEFACTOS` (contracts/salidas.md), `AVISO` y `AVISO_LIMITE` («los sensores explican la decisión del modelo, no la causa física del evento») y los textos de motivo de respaldo
- [X] T004 Crear `tests/explicabilidad/ayudas_explicabilidad.py` y `tests/explicabilidad/conftest.py`: `Clasificador` de Etapa 1 pequeño y determinista entrenado en segundos sobre ventanas sintéticas donde solo `P` distingue LOCA de NORM (sensor decisivo conocido), `Clasificador` de Etapa 2 sobre 2 canales con PWR decisivo, series `(T, 26)` y `(T, 2)`, `Referencia` construida a mano y corridas sintéticas con `modelo.json` mínimo (escalador, familias, listas de entrenamiento/validación/prueba)
- [X] T005 [P] Crear `tests/explicabilidad/unit/test_explicabilidad_catalogo.py`: (a) las 26 variables coinciden en nombre y orden con `VARIABLES_ENTRADA` y `PWR` figura aparte; (b) unidades fijadas por el catálogo (`P` bar, `TAVG` °C, `WRCA` t/h, `LVPZ` %, `LVCR` m, `RM1` PCTRAN); (c) el ruido de `P` es 0,4 y el de `RM1` se calcula como 5 % de la referencia; (d) una variable sin unidad documentada devuelve unidad vacía sin inventarla; (e) `PWR` figura en % y sin ruido documentado (`ruido` devuelve `None`)
- [X] T006 [P] Crear `tests/explicabilidad/unit/test_explicabilidad_referencia.py`: (a) la referencia es la mediana por sensor de las filas de las corridas NORM listadas como entrenamiento; (b) ignora corridas de validación, de prueba y de evento; (c) está escalada con el escalador guardado; (d) sin corridas NORM de entrenamiento → `ValueError`; (e) una corrida de prueba listada también en entrenamiento → `ErrorFuga`; (f) para la Etapa 2, mediana de la desviación pico de PWR y PWNT de esas corridas NORM; (g) un id del `modelo.json` que no existe entre las corridas usables → `ValueError` que pide regenerar el modelo
- [X] T007 [P] Crear `tests/explicabilidad/unit/test_explicabilidad_juego.py` (`importorskip("torch")`): (a) con todos los sensores presentes el valor es la probabilidad del clasificador guardado; (b) con todos en referencia es el valor base; (c) la ventana de una coalición toma los sensores ausentes de la referencia y los presentes de la serie; (d) alterar filas posteriores al instante no cambia el valor (causalidad); (e) con menos de 30 filas la ventana repite la fila 0 como en 005; (f) forma inválida o valores no finitos → `ValueError`
- [X] T008 [P] Crear `tests/explicabilidad/unit/test_explicabilidad_atribucion.py`: (a) `oclusion` da `p − p(sin j)` para cada sensor; (b) SHAP cumple Σ aportes = probabilidad − base con error ≤ 1e-6; (c) con 2 jugadores SHAP coincide con la fórmula de Shapley enumerada a mano; (d) en la serie sintética el sensor decisivo encabeza el ranking con SHAP y con oclusión (SC-004); (e) misma semilla → mismos aportes; (f) `acuerdo` da la coincidencia de los primeros sensores y la correlación de Spearman en casos hechos a mano (idénticos, invertidos, parciales)
- [X] T009 Ejecutar las pruebas de T005–T008 y comprobar que **fallan**
- [ ] T010 [P] Crear `src/explicabilidad/catalogo.py`: `SENSORES` con nombre en español, unidad, ruido y decimales de las 26 variables y de `PWR`, con la fuente anotada (research.md §5); `sensor(variable)` y `ruido(variable, referencia)`
- [ ] T011 [P] Crear `src/explicabilidad/referencia.py`: dataclass `Referencia` (data-model.md), `referencia_etapa1(corridas, configuracion)` y `referencia_etapa2(corridas, configuracion, canales)`; verifica que las corridas explicadas no estén en entrenamiento ni validación (`ErrorFuga` de `preparacion_pwr3l.verificacion`) y que todos los ids del `modelo.json` existan entre las corridas usables
- [ ] T012 Crear `src/explicabilidad/juego.py`: `Juego` con `valor(coaliciones)` que construye las ventanas mezclando serie real y referencia y devuelve la probabilidad de la clase, reutilizando `ventanas` de 005 y el escalador del clasificador guardado; `valor_base` y `probabilidad`
- [ ] T013 Crear `src/explicabilidad/atribucion.py`: `aportes_shap(juego, semilla, nsamples)` con `shap.KernelExplainer` (fondo en ceros, instancia en unos, `np.random.seed(semilla)`), `aportes_oclusion(juego)` y `acuerdo(a, b, k)`; error claro si SHAP no está instalado

**Checkpoint**: los dos métodos entregan aportes firmados, aditivos y deterministas sobre el juego.

---

## Phase 3: User Story 1 - Explicar el diagnóstico de la Etapa 1 con sensores y una frase en unidades físicas (Priority: P1) MVP

**Goal**: dado un diagnóstico de Etapa 1 en un instante, devolver los 3 sensores que lo justifican con su aporte y una frase en unidades físicas.

**Independent Test**: con el clasificador sintético, la explicación de LOCA lista 3 sensores, con el decisivo primero, frases en unidades del catálogo y el aviso consultivo.

- [ ] T014 [P] [US1] Crear `tests/explicabilidad/unit/test_explicabilidad_frases.py`: (a) un sensor que baja más de 3σ dice «bajó X bar … (de a a b bar)»; (b) uno que sube dice «subió»; (c) uno dentro de 3σ dice «se mantuvo estable» sin inventar tendencia; (d) con menos de 30 filas cita los segundos reales («en los últimos 12 s»); (e) compara el valor final con la referencia normal («por debajo de lo normal (158,2 bar)»); (f) una variable sin unidad omite la unidad y lo declara; (g) un par A/B juntos entre los primeros añade la nota de redundancia; (h) el aporte y la clase aparecen en la frase; (i) la frase de NORM sin desviaciones dice que ningún sensor se destaca
- [ ] T015 [P] [US1] Crear `tests/explicabilidad/unit/test_explicabilidad_explicador_etapa1.py`: (a) `explicar_etapa1` devuelve el diccionario de data-model.md con hasta 3 principales (aporte positivo ≥ 0,01) ordenados por aporte a favor de la clase; (b) el sensor decisivo encabeza LOCA; (c) un diagnóstico INCIERTO devuelve la explicación de las dos clases más probables marcando que no hay diagnóstico firme; (d) NORM sin aportes por encima de 0,01 declara que ningún sensor se destaca; (e) los valores citados coinciden con la serie (SC-003); (f) forma inválida, no finita o menos de 5 filas → `ValueError`; (g) alterar filas posteriores al instante no cambia la explicación; (h) incluye el aviso consultivo y la aclaración de no causalidad
- [ ] T016 [US1] Ejecutar las pruebas de T014–T015 y comprobar que **fallan**
- [ ] T017 [P] [US1] Crear `src/explicabilidad/frases.py`: `frase_sensor(variable, ventana, aporte, clase, referencia, ...)` y `nota_redundancia(pares)` (research.md §6)
- [ ] T018 [US1] Crear `src/explicabilidad/explicador.py` con `explicar_etapa1(clasificador, serie, referencia, *, metodo, k, semilla)` para los métodos `shap` y `oclusion` (contracts/cli.md), con los casos INCIERTO y NORM (research.md §9)

**Checkpoint**: la Etapa 1 se explica con SHAP o con oclusión, con frases en unidades físicas.

---

## Phase 4: User Story 2 - Explicar el diagnóstico de la Etapa 2 (rama caliente o fría) (Priority: P1)

**Goal**: explicar la rama decidida con los dos canales (PWR y PWNT) y «no aplica» cuando la Etapa 1 no dice LOCA.

**Independent Test**: con el clasificador sintético de Etapa 2, el canal decisivo encabeza la explicación y el resto de familias devuelve «no aplica» sin ejecutar cálculos.

- [ ] T019 [P] [US2] Crear `tests/explicabilidad/unit/test_explicabilidad_explicador_etapa2.py`: (a) `explicar_etapa2` lista los 2 canales con aporte a favor de la rama decidida y una frase por canal con `%`; (b) el canal decisivo es el primero; (c) con `familia_etapa1 != "LOCA"` devuelve `NO_APLICA` y no llama al modelo ni a SHAP (se comprueba con un espía); (d) un diagnóstico `UNCERTAIN` declara la abstención y muestra los aportes hacia cada rama sin confirmar; (e) con 2 jugadores el resultado de SHAP es exacto (coincide con la enumeración); (f) forma inválida → `ValueError`; (g) la salida incluye el aviso consultivo y la aclaración de que los canales explican la decisión del modelo, no la causa física ni la regla de ATWS; (h) la frase de cada canal cita el pico en % sin la distinción «subió/estable» de la Etapa 1
- [ ] T020 [US2] Ejecutar la prueba de T019 y comprobar que **falla**
- [ ] T021 [US2] Añadir `explicar_etapa2` a `src/explicabilidad/explicador.py` y la frase de canal (desviación pico en %) a `src/explicabilidad/frases.py`

**Checkpoint**: las dos etapas se explican de forma independiente.

---

## Phase 5: User Story 3 - Respaldo por oclusión y contraste con SHAP (Priority: P1)

**Goal**: el método `auto` usa SHAP y cae a oclusión con el motivo registrado; el método `ambos` calcula los dos y su acuerdo.

**Independent Test**: simulando SHAP ausente o con fallo, la explicación sale por oclusión con el mismo formato, y con `ambos` se obtiene el acuerdo.

- [ ] T022 [P] [US3] Crear `tests/explicabilidad/unit/test_explicabilidad_respaldo.py`: (a) con `shap` ausente (`sys.modules` parcheado) `metodo="auto"` devuelve `metodo="oclusion"` y `motivo_metodo="SHAP no disponible"` con el mismo formato (SC-002); (b) con un error forzado en SHAP, ese diagnóstico sale por oclusión con el error en el motivo y el diagnóstico siguiente vuelve a usar SHAP; (c) si la aditividad de SHAP se incumple, cae a oclusión con el motivo «aditividad no cumplida»; (d) `metodo="shap"` sin la biblioteca lanza `RuntimeError`; (e) `metodo="ambos"` devuelve los dos conjuntos de aportes, la coincidencia de los 3 primeros y la correlación; (f) `metodo="oclusion"` nunca importa `shap`
- [ ] T023 [US3] Ejecutar la prueba de T022 y comprobar que **falla**
- [ ] T024 [US3] Completar `explicar_etapa1` y `explicar_etapa2` en `src/explicabilidad/explicador.py` con `auto` (SHAP con respaldo y motivo), `ambos` y el control de aditividad (FR-007, FR-008, FR-016)

**Checkpoint**: la explicación siempre se entrega y los dos métodos se pueden contrastar.

---

## Phase 6: User Story 4 - Medir fidelidad y consistencia con datos reales y publicar (Priority: P2)

**Goal**: evaluar sobre las corridas de prueba, publicar las tablas y el reporte con un comando.

**Independent Test**: sobre corridas sintéticas el comando publica las siete salidas, el sensor decisivo encabeza las frecuencias y dos ejecuciones con la misma semilla son idénticas salvo `tiempos.csv`.

- [ ] T025 [P] [US4] Crear `tests/explicabilidad/unit/test_explicabilidad_evaluacion.py`: (a) `instantes_prueba` elige +10 s y +30 s del inicio en corridas de evento y t = 60 s en NORM, sin salirse de la corrida; (b) la frecuencia de sensores cuenta cada diagnóstico una vez por método; (c) la fidelidad compara la caída al ocluir los señalados con la caída media al azar (sorteos con semilla, reproducibles); (d) `supera_azar` es falso cuando el ranking es el peor posible; (e) la evaluación de la Etapa 2 usa solo corridas LOCA y LOCAC de prueba con la Etapa 1 ideal; (f) los tiempos se devuelven aparte de las tablas; (g) los sorteos al azar usan un generador propio (`default_rng(semilla + índice)`): el resultado no cambia si antes se llama a SHAP; (h) con k = 1 (Etapa 2) la fidelidad y el acuerdo comparan solo el primer canal
- [ ] T026 [P] [US4] Crear `tests/explicabilidad/unit/test_explicabilidad_reporte.py`: (a) los CSV tienen las columnas de contracts/salidas.md, 6 decimales y orden determinista; (b) `reporte.txt` y `explicabilidad.json` llevan el aviso y las limitaciones (redundancia, pocas corridas, no causal); (c) los resultados desfavorables (no supera al azar, acuerdo bajo) aparecen igual que los favorables; (d) sin SHAP, `acuerdo.csv` queda en blanco y el JSON lo declara; (e) `tiempos.csv` es el único archivo con valores que dependen de la máquina
- [ ] T027 [P] [US4] Crear `tests/explicabilidad/integration/test_explicabilidad_cli.py` con corridas y modelos sintéticos guardados en disco: (a) el comando publica los siete archivos y devuelve 0; (b) dos ejecuciones con la misma semilla dan archivos idénticos salvo `tiempos.csv`; (c) `--sin-shap` publica por oclusión; (d) una corrida de prueba listada en entrenamiento da error de fuga y código 1 sin publicar nada; (e) falta de `modelo.pt` o `modelo.json` da código 1 con mensaje en español; (f) la publicación es atómica (un fallo a mitad no deja archivos parciales); (g) un `modelo.json` con ids de corrida inexistentes da código 1 con el mensaje de regenerar el modelo
- [ ] T028 [P] [US4] Crear `tests/explicabilidad/integration/test_explicabilidad_real.py`: omitida sin `IANUCLEAR_DATOS` o sin `modelos/etapa1` y `modelos/etapa2`; con datos reales, el 100 % de los diagnósticos de prueba tiene explicación (SC-001), la aditividad se cumple en cada una y los valores citados coinciden con los datos (SC-003)
- [ ] T029 [US4] Ejecutar las pruebas de T025–T028 y comprobar que **fallan** (T028 se omite sin datos)
- [ ] T030 [P] [US4] Crear `src/explicabilidad/evaluacion.py`: `instantes_prueba`, `evaluar_etapa1`, `evaluar_etapa2`, tablas de frecuencia, fidelidad, acuerdo y tiempos (research.md §7 y §8), con sorteos de azar por `default_rng(semilla + índice)`
- [ ] T031 [P] [US4] Crear `src/explicabilidad/reporte.py`: `explicaciones.csv`, `resumen_sensores.csv`, `fidelidad.csv`, `acuerdo.csv`, `explicabilidad.json`, `reporte.txt` y `tiempos.csv` según contracts/salidas.md
- [ ] T032 [US4] Crear `src/explicabilidad/cli.py` (y completar `__main__.py`): carga de modelos y datos, verificación de fuga, referencia, evaluación y publicación atómica con `preparacion_datos.salida.publicar`; códigos de salida de contracts/cli.md

**Checkpoint**: las cuatro historias funcionan; el comando regenera las salidas.

---

## Phase 7: Polish y cierre

- [ ] T033 Ejecutar `quickstart.md` con los datos reales de PWR 3L (regenerando `modelos/etapa1` y `modelos/etapa2` si faltan): revisar los resultados, anotarlos con honestidad (también los desfavorables) en la sección «Resultados con datos reales» y comprobar que dos ejecuciones dan las mismas tablas
- [ ] T034 [P] Añadir al `README.md` la sección «Explicabilidad local con SHAP (funcionalidad 015)» con el comando, las salidas, el respaldo por oclusión y las limitaciones
- [ ] T035 Ejecutar toda la suite (`pytest`) con y sin `IANUCLEAR_DATOS`, marcar las tareas como completadas y cerrar la sesión de métricas con `speckit-metricas-cerrar` registrando el modelo

---

## Dependencies & Execution Order

- **Setup (T001–T002)** → **Foundational (T003–T013)** bloquea todas las historias.
- **US1 (T014–T018)** depende de la base; **US2 (T019–T021)** y **US3 (T022–T024)** dependen de US1 (comparten `explicador.py`), no entre sí en lo funcional.
- **US4 (T025–T032)** depende de US1–US3; **Polish (T033–T035)** al final.
- Dentro de cada historia: pruebas → comprobar que fallan → código.

### Parallel Opportunities

- T005–T008 (pruebas de la base) y T010–T011 (catálogo y referencia) en paralelo.
- T014 y T015; T025–T028; T030 y T031.

## Implementation Strategy

1. **MVP**: Setup + Foundational + US1 (Etapa 1 explicada con SHAP y oclusión).
2. Añadir US2 (Etapa 2), US3 (respaldo y contraste) y US4 (evaluación real y comando).
3. Cerrar con los resultados reales, el README y la suite completa.
