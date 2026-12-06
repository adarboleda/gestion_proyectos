# Tasks: Búsqueda del tamaño de la red FNN-SELU con validación cruzada (PWR 3L)

**Input**: Documentos de diseño en `/specs/012-busqueda-tamano-fnn/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (`cli.md`, `salidas.md`), quickstart.md

**Tests**: Solicitados (constitución): en cada historia las pruebas se escriben antes del código y se comprueba que fallan.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: archivos distintos, sin dependencias pendientes · **[Story]**: US1, US2, US3
- Código en `src/busqueda_fnn/`; pruebas en `tests/busqueda/unit/` y `tests/busqueda/integration/`
- No se modifica `preparacion_pwr3l` (002–004): solo se importa
- Commits `test(012)`/`feat(012)`/`docs(012)`; trailer `Causa:` si se elimina o reescribe código

---

## Phase 1: Setup

- [ ] T001 Añadir a `pyproject.toml` el guion `buscar-tamano-fnn = "busqueda_fnn.cli:main"` (y 012 en la descripción) y `resultados_busqueda_fnn/` al `.gitignore`; reinstalar en modo editable
- [ ] T002 [P] Crear `src/busqueda_fnn/__init__.py`, `src/busqueda_fnn/__main__.py` y las carpetas `tests/busqueda/unit/` y `tests/busqueda/integration/`

---

## Phase 2: Foundational

- [ ] T003 Crear `src/busqueda_fnn/config.py`: `ANCHOS = (32, 64, 128, 256)`, `PROFUNDIDADES = (3, 5, 6)`, `REFERENCIA = (10, 6)`, `PARTICIONES = 5`, `UMBRAL_PLENA = 0.98`, `LIMITES_DNBR = (1.0, 5.0)`, `EPOCAS = 20`, `TASA_APRENDIZAJE = 3e-4`, `LOTE = 256`, `DESV_MIN_X = 1e-2`, `RECORTE_X = 10.0`, `SALIDA_POR_DEFECTO = "resultados_busqueda_fnn"`, nombres de archivos, aviso consultivo (contracts/salidas.md) y la dataclass `Configuracion` (`nombre "<ancho>x<profundidad>"`, `ancho`, `profundidad`, `referencia`, `parametros`) con `configuraciones()` → 12 de la cuadrícula por ancho y profundidad crecientes + referencia al final
- [ ] T004 Crear `tests/busqueda/ayudas_busqueda.py` y `tests/busqueda/conftest.py`: corridas sintéticas a partir de `construir_sinteticas()` de `tests/etapa1/conftest.py` (cargado por ruta con `importlib`), con PWNT = 100 hasta el inicio del evento y caída posterior en las de evento, DNBR ≈ 2,3 a plena potencia que sube tras la caída (con valores > 5 para probar el acotado) y TPCT ≈ 549 función de TAVG; fixture `sinteticas_fnn` que devuelve corridas nuevas en cada prueba

---

## Phase 3: User Story 1 - Comparar los tamaños de red con validación cruzada sin fuga (Priority: P1) MVP

**Goal**: entradas causales, particiones por grupos y familia, red FNN-SELU, métricas por región y validación cruzada de las 13 configuraciones.

**Independent Test**: con corridas sintéticas, un resultado por configuración y partición, sin corridas ni grupos compartidos, con el error en plena potencia y en global.

- [ ] T005 [P] [US1] Crear `tests/busqueda/unit/test_busqueda_caracteristicas.py`: (a) `entradas(corrida)` tiene forma (300, 130) y su fila 0 de Δ es cero; (b) la fila t no cambia si se alteran los datos posteriores a t (causalidad); (c) media, máximo, mínimo y desviación acumulados coinciden con el cálculo directo sobre [0, t] en una serie hecha a mano; (d) no usa ninguna variable de margen (alterar DNBR, TPCT, SCMA… no cambia las entradas); (e) `objetivos` acota el DNBR a [1, 5] y deja TPCT igual; (f) `plena_potencia` marca `PWNT ≥ 0,98·PWNT(0)` (97,9 % fuera, 98 % dentro)
- [ ] T006 [P] [US1] Crear `tests/busqueda/unit/test_busqueda_particiones.py`: (a) `formar_particiones(grupos, k, semilla)` da k particiones cuya evaluación cubre cada corrida una sola vez; (b) ningún grupo queda partido y entrenamiento ∩ evaluación = ∅; (c) cada partición evalúa las tres familias cuando hay ≥ k grupos de cada una; (d) misma semilla → mismas particiones, sin depender del orden de la lista; (e) `verificar_particiones` lanza `ErrorFuga` si una corrida de prueba entra o si un grupo aparece en dos particiones; (f) k < 2 o una familia con menos grupos que k → `ValueError`
- [ ] T007 [P] [US1] Crear `tests/busqueda/unit/test_busqueda_red.py` (`importorskip("torch")`): (a) `construir_red(ancho, profundidad)` tiene `profundidad` capas Linear+SELU y una salida Linear(2); (b) `contar_parametros` coincide con la fórmula de data-model.md (10×6 → 130·10+10 + 5·(10·10+10) + 10·2+2 = 1 882); (c) pesos con desviación ≈ √(1/fan_in) y sesgos cero; (d) `entrenar` ajusta el escalador solo con las corridas recibidas y `predecir` devuelve (300, 2) en unidades físicas con el DNBR en [1, 5]; (e) dos entrenamientos con la misma semilla dan predicciones idénticas; (f) una pérdida no finita da estado «fallido»
- [ ] T008 [P] [US1] Crear `tests/busqueda/unit/test_busqueda_metricas.py`: (a) `metricas_region(y, pred, mascara)` calcula MAE, RMSE y R² por objetivo, y `None` si la máscara está vacía; (b) `error_combinado` = (MAE_dnbr/σ_dnbr + MAE_pct/σ_pct)/2 con σ dadas; (c) `escalas_region(corridas)` calcula σ de cada objetivo en plena potencia y en global con las corridas de entrenamiento; (d) `resumir(resultados)` da por configuración la media, la desviación y el error estándar entre particiones, sin promediar particiones fallidas ni regiones `None`
- [ ] T009 [P] [US1] Crear `tests/busqueda/unit/test_busqueda_validacion.py` (`importorskip("torch")`, corridas sintéticas, 1 época, dos configuraciones pequeñas): `validacion_cruzada(corridas_por_id, particiones, configuraciones, epocas, semilla)` da un `ResultadoParticion` por configuración y partición, con filas de plena y global iguales a las de la evaluación, y la misma salida en dos ejecuciones
- [ ] T010 [US1] Ejecutar las pruebas de T005–T009 y comprobar que **fallan**
- [ ] T011 [P] [US1] Crear `src/busqueda_fnn/caracteristicas.py`: `entradas`, `objetivos`, `plena_potencia` y `apilar(corridas)` (research.md R1, data-model.md)
- [ ] T012 [P] [US1] Crear `src/busqueda_fnn/particiones.py`: dataclass `Particion` (data-model.md), `formar_particiones(grupos, k, semilla)` estratificada por familia (research.md R4) y `verificar_particiones(particiones, reparto)` con `ErrorFuga` de `preparacion_pwr3l.verificacion`
- [ ] T013 [P] [US1] Crear `src/busqueda_fnn/red.py`: `construir_red`, `contar_parametros`, `Escalador`, `entrenar(corridas, configuracion, epocas, semilla)` → `Estimador` y `predecir(estimador, corrida)` (research.md R2, R3, R7)
- [ ] T014 [US1] Crear `src/busqueda_fnn/metricas.py`: `metricas_region`, `escalas_region`, `error_combinado`, `resumir` (research.md R5; data-model.md `ResultadoParticion`, `ResumenConfiguracion`)
- [ ] T015 [US1] Crear `src/busqueda_fnn/busqueda.py`: `ResultadoParticion` y `validacion_cruzada(...)` con la semilla de cada entrenamiento de research.md R7 y el avance por configuración en la salida de error (depende de T011–T014)
- [ ] T016 [US1] Ejecutar `python -m pytest tests/busqueda` y comprobar que pasan

---

## Phase 4: User Story 2 - Elegir el tamaño por el error en plena potencia y compararlo con la referencia (Priority: P1)

**Goal**: regla de un error estándar, comparación con la referencia 10 × 6, evaluación única en prueba y comando que publica el resultado.

**Independent Test**: con resultados conocidos, la regla elige la configuración esperada; el comando entrena la elegida y la referencia una vez y las evalúa en prueba.

- [ ] T017 [P] [US2] Añadir a `tests/busqueda/unit/test_busqueda_metricas.py`: (a) `elegir(resumenes)` toma la de menor error combinado en plena potencia cuando ninguna otra cae dentro de su error estándar; (b) entre las candidatas dentro del umbral elige la de menor error global y, si empatan, la de menos parámetros; (c) la referencia y las configuraciones con alguna partición fallida no pueden ser elegidas; (d) informa `por_error_global`, `coincide_con_global` y `referencia_igual_o_mejor`; (e) ninguna configuración válida → `ValueError`; (f) `comparar_con_referencia` calcula la diferencia pareada por partición (referencia − configuración), su error estándar y `mejora_significativa`
- [ ] T018 [P] [US2] Crear `tests/busqueda/integration/test_busqueda_cli.py` (corridas sintéticas sustituyendo `cargar_corridas` del módulo `cli`, `--epocas 1`, `--particiones 3`): código 0; publica `busqueda.json` y `reporte.txt` con el aviso, la elegida, la elegida por error global y la comparación con 10x6; ninguna corrida de prueba en `datos.particiones[*].evaluacion`; la prueba se evalúa una sola vez por modelo final (elegida y referencia) y después de la elección; `--particiones 1` o `--epocas 0` → código 1 sin crear la salida; reparto que no pasa `verificar_reparto` (`ErrorFuga`), origen sin corridas usables (`ErrorDatos`) y todas las configuraciones de la cuadrícula fallidas → código 1 sin crear la salida; sin PyTorch → código 3
- [ ] T019 [US2] Ejecutar las pruebas de T017–T018 y comprobar que **fallan**
- [ ] T020 [US2] Añadir a `src/busqueda_fnn/metricas.py` `elegir` y `comparar_con_referencia` (research.md R6; data-model.md `Eleccion`)
- [ ] T021 [US2] Añadir a `src/busqueda_fnn/busqueda.py` `evaluar_final(corridas_entrenamiento, corridas_prueba, configuraciones, epocas, semilla)` → `EvaluacionPrueba` por modelo (data-model.md)
- [ ] T022 [US2] Crear `src/busqueda_fnn/reporte.py` (`construir_datos`, `serializar_json`, `formatear_reporte` con las secciones 1–7 de contracts/salidas.md) y `src/busqueda_fnn/cli.py` con `main(argv)` según contracts/cli.md: cargar → reparto y `verificar_reparto` → particiones y su verificación → validación cruzada → resumen, elección y referencia → evaluación final → publicar con `preparacion_datos.salida.publicar` → imprimir; códigos 1 y 3 (depende de T015, T020, T021)
- [ ] T023 [US2] Ejecutar `python -m pytest tests/busqueda` y comprobar que pasan

---

## Phase 5: User Story 3 - Reporte reproducible para el informe del proyecto (Priority: P2)

**Goal**: tablas CSV por partición, resumen y prueba, con el aviso, publicadas juntas y reproducibles.

**Independent Test**: dos ejecuciones con la misma semilla dan tablas idénticas; todas las salidas llevan el aviso; un fallo no deja salida a medias.

- [ ] T024 [P] [US3] Crear `tests/busqueda/unit/test_busqueda_reporte.py` y ampliar `tests/busqueda/integration/test_busqueda_cli.py`: (a) `particiones.csv` empieza con `# aviso:` y tiene las columnas de contracts/salidas.md en ese orden y 13 × K filas; (b) `resumen.csv` tiene 13 filas ordenadas por `error_combinado_plena_media`, con `candidata` y una sola `elegida`; (c) `prueba.csv` tiene 2 filas (elegida y referencia); (d) dos ejecuciones con la misma semilla dan `particiones.csv` idéntico salvo la columna `segundos`, y `resumen.csv` y `prueba.csv` idénticos; (e) si falla la escritura de un archivo, la carpeta de salida queda como estaba; (f) otros archivos de la carpeta de salida no se tocan; (g) una configuración fallida en una partición aparece con estado «fallido» en `particiones.csv` y en la sección de fallidas de `reporte.txt`
- [ ] T025 [US3] Ejecutar las pruebas de T024 y comprobar que **fallan**
- [ ] T026 [US3] Añadir a `src/busqueda_fnn/reporte.py` `serializar_particiones_csv`, `serializar_resumen_csv` y `serializar_prueba_csv`, y publicar los cinco archivos desde `src/busqueda_fnn/cli.py`; como cambia líneas creadas en T022, su commit lleva el trailer `Causa: requisito` (US3 amplía las salidas)
- [ ] T027 [US3] Ejecutar `python -m pytest tests/busqueda` y comprobar que pasan

---

## Phase 6: Polish

- [ ] T028 [P] Crear `tests/busqueda/integration/test_busqueda_real.py` (se omite sin `datos_reales.ruta_pwr3l()` o sin PyTorch; `--epocas 2` para acotar el tiempo): código 0; `particiones.csv` con 65 filas; reparto 63/15/13; ninguna corrida de prueba en las particiones y cada grupo en una sola; origen sin cambios (hash)
- [ ] T029 [P] Añadir al `README.md` la sección «Búsqueda del tamaño de la red FNN-SELU (funcionalidad 012)»: qué compara, la región de plena potencia, la regla de elección, el comando, los archivos y cómo leer el resultado
- [ ] T030 Ejecutar `buscar-tamano-fnn` con los datos reales dos veces (comprobar tablas idénticas salvo `segundos`), medir el tiempo y anotar los resultados en «Resultados con datos reales» de `specs/012-busqueda-tamano-fnn/quickstart.md`
- [ ] T031 Ejecutar la suite completa con `IANUCLEAR_DATOS` y comprobar que todo pasa

---

## Dependencies & Execution Order

- Setup → Foundational → US1 → US2 (usa la validación cruzada de US1) → US3 (amplía las salidas de US2) → Polish
- Paralelo: T002 con T001; en US1, las pruebas T005–T009 y la implementación T011–T013; en US2, T017 con T018

## Parallel Example: User Story 1

```text
T005 test_busqueda_caracteristicas.py  |  T006 test_busqueda_particiones.py  |  T007 test_busqueda_red.py  |  T008 test_busqueda_metricas.py
T011 caracteristicas.py                |  T012 particiones.py                |  T013 red.py
```

## Implementation Strategy

1. Setup + Foundational
2. US1: validación cruzada de las 13 configuraciones (MVP: ya permite comparar tamaños)
3. US2: elección, referencia, prueba única y comando
4. US3: tablas CSV y reproducibilidad
5. Polish: datos reales, README y resultados

## Notes

- La red elegida la usará la red de margen del sistema consultivo; integrarla queda fuera.
