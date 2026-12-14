# Tasks: Evaluación integrada de la Fase 4 y documentación (PWR 3L)

**Input**: Documentos de diseño en `/specs/016-evaluacion-integrada-fase4/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (`cli.md`, `salidas.md`), quickstart.md

**Tests**: Solicitados (constitución): en cada historia las pruebas se escriben antes del código y se comprueba que fallan.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: archivos distintos, sin dependencias pendientes · **[Story]**: US1 a US5
- Código en `src/evaluacion_fase4/`; pruebas en `tests/evaluacion_fase4/unit/` y `tests/evaluacion_fase4/integration/`
- No se modifica ningún paquete existente de `src/`: solo se importan (`git diff --stat 015-explicabilidad-shap -- src/` solo debe mostrar `src/evaluacion_fase4/`)
- Commits `test(016)`/`feat(016)`/`docs(016)`; trailer `Causa:` si se elimina o reescribe código
- Pruebas con modelos: `pytest.importorskip("torch")`; con SHAP: `pytest.importorskip("shap")`
- Se reutilizan los clasificadores sintéticos de `tests/explicabilidad/ayudas_explicabilidad.py` (se añade `tests/explicabilidad` al `PYTHONPATH` de las pruebas, como ya hace 015)

---

## Phase 1: Setup

- [X] T001 Añadir a `pyproject.toml` el guion `evaluar-fase4 = "evaluacion_fase4.cli:main"` y 016 en la descripción, y `resultados_evaluacion_fase4/` al `.gitignore`; reinstalar en modo editable con los extras `modelo` y `explicabilidad`
- [X] T002 [P] Crear `src/evaluacion_fase4/__init__.py`, `src/evaluacion_fase4/__main__.py` (`sys.exit(main())`) y las carpetas `tests/evaluacion_fase4/unit/` y `tests/evaluacion_fase4/integration/`
- [X] T003 [P] Crear `src/evaluacion_fase4/config.py`: `SEMILLA = 42`, `UMBRAL = 0.80`, `TAU_MIN_S = 5`, `PRIMEROS_S = 30` (ventana de la meta de errores con confianza alta), `MODELOS_POR_DEFECTO = "modelos"`, `SALIDA_POR_DEFECTO = "resultados_evaluacion_fase4"`, `ARTEFACTOS` (los ocho de contracts/salidas.md), estados de ATWS (`sin demanda`, `en espera`, `posible ATWS`, `sin ATWS`), fases (`sin_falla`, `antes_falla`, `desde_falla`, `sin_referencia`), `AVISO` y `AVISO_LIMITE` importados de 015, y las metas importadas de `tiempo_deteccion.config` (`META_DIAGNOSTICO_S`, `META_ATWS_S`)

---

## Phase 2: Foundational (componentes, verificación de fuga y ayudas de prueba)

- [X] T004 Crear `tests/evaluacion_fase4/ayudas_fase4.py` y `tests/evaluacion_fase4/conftest.py`: corridas sintéticas de prueba de las cinco clases (NORM, LOCA, LOCAC, TRIP_OK, ATWS) de 300 filas con 33 variables, con inicio de evento, instante de falla y señal de demanda conocidos; un estimador térmico falso por duck typing (`estimar(serie)` → `dnbr` y `pct` causales); un `Componentes` armado a mano con los clasificadores de 015, la regla calibrada solo con entrenamiento y referencias; y `guardar_modelos` que escribe `modelo.pt` y `modelo.json` de las tres etapas (`Componentes` se importa de forma diferida porque se define en T007)
- [X] T005 [P] [US5] Crear `tests/evaluacion_fase4/unit/test_fase4_componentes.py`: (a) los modelos cuyas listas coinciden con el reparto se aceptan; (b) un id del `modelo.json` que no existe → `ErrorModelo` con «regenere el modelo»; (c) una corrida de prueba en entrenamiento o validación de cualquiera de los tres modelos → `ErrorFuga` con «FUGA DE DATOS»; (d) una corrida de prueba de la Etapa 2 que sea de entrenamiento o validación de la Etapa 1 → `ErrorFuga`; (e) la regla de ATWS se calibra solo con casos de entrenamiento (con un caso ajeno → `ValueError`); (f) falta un `modelo.pt` → `ErrorModelo` que nombra el modelo y el comando para obtenerlo
- [X] T006 Ejecutar las pruebas de T005 y comprobar que **fallan**
- [X] T007 [US5] Crear `src/evaluacion_fase4/componentes.py`: dataclass `Componentes` (corridas de prueba con su conjunto, clasificadores de Etapa 1 y 2, estimador, regla y resultado de la regla por corrida, instante de la falla e inicio del evento por corrida, series crudas de la Etapa 2, referencias de 015, semilla); `verificar_modelos(corridas, reparto, configuraciones)` y `cargar_componentes(origen, modelos, semilla)` que reconstruyen el reparto con `repartir(formar_grupos(...))`, verifican con `verificar_reparto` y calibran la regla con `regla_atws.cli.construir_casos` y `calibrar`; errores `ErrorModelo` y `ErrorFuga`

**Checkpoint**: los componentes cargan y la fuga se rechaza antes de calcular nada.

---

## Phase 3: US1 — Línea de tiempo con la recomendación integrada (P1) 🎯

**Objetivo**: para cada corrida de prueba y cada segundo, una recomendación integrada y causal.

**Prueba independiente**: con los componentes sintéticos, la línea de tiempo tiene una fila por corrida y segundo con todos los componentes o su motivo.

- [ ] T008 [P] [US1] Crear `tests/evaluacion_fase4/unit/test_fase4_linea_tiempo.py` (`importorskip("torch")`): (a) una fila por corrida de prueba y segundo (corridas × 300); (b) los segundos 0 a 4 tienen `diagnostico = SIN_DIAGNOSTICO`, `procedimiento = ninguno` y no se inventa un diagnóstico; (c) con familia distinta de LOCA la `rama` es `NO_APLICA` y la Etapa 2 no se ejecuta (se comprueba con un modelo que falla si se llama); (c2) con familia LOCA y la Etapa 2 abstenida (`UNCERTAIN`) la `rama` lo declara, ninguna rama figura como confirmada y se marca revisión humana (FR-007); (d) con diagnóstico `INCIERTO` el `procedimiento` es `ninguno` y `revision_humana` es verdadero; (e) la `decision_atws` pasa de `sin demanda` a `en espera` y a `posible ATWS` sin saltarse la espera, y `procedimiento` no contiene `FR-S.1` antes del segundo de decisión; (f) si la regla dice `posible ATWS` y el diagnóstico no es TRANS, `conflicto_atws` es verdadero y el procedimiento sigue la tabla fija de 014; (g) las alertas térmicas solo aparecen con `segundo ≥ t_demanda` y `alertas_acumuladas` cuenta hasta ese segundo; (h) sin demanda (NORM) no hay alertas; (i) causalidad: alterar las filas posteriores a `t` no cambia la fila de `t`; (j) `familia_real_t` es NORM antes de la falla y la familia de la clase desde la falla, y `procedimiento_esperado` es `ninguno` antes de la falla y en NORM; (k) `resultado_procedimiento` es `coincide`, `ninguno` o `distinto` según research.md §9
- [ ] T009 Ejecutar las pruebas de T008 y comprobar que **fallan**
- [ ] T010 [US1] Crear `src/evaluacion_fase4/linea_tiempo.py`: `estado_atws(resultado, segundo)`, `diagnostico_en(probabilidades)` (≥ 0,80 o `INCIERTO`), `armar_linea_tiempo(componentes)` que usa `tiempo_deteccion.reproduccion.reproducir` para la Etapa 1, `clasificar(serie[:t+1], familia)` de la Etapa 2 solo si la familia es LOCA, `mapeo_eop.mapeo.procedimiento` y `alertas_termicas` (estimadas y reales, con el mismo `t_demanda` y los mismos límites); cada fila con los campos de data-model.md «Registro de línea de tiempo»; ejecutar las pruebas de T008 y comprobar que **pasan**

**Checkpoint**: la línea de tiempo se arma de forma causal y completa.

---

## Phase 4: US2 — Explicación en los instantes explicados (P1)

**Objetivo**: guardar la explicación junto a la recomendación en +10 s, +30 s y t = 60 s (NORM).

- [ ] T011 [P] [US2] Crear `tests/evaluacion_fase4/unit/test_fase4_explicaciones.py` (`importorskip("torch")`): (a) los instantes explicados son los de `explicabilidad.evaluacion.instantes_prueba` y los fuera de las 300 filas se omiten y se cuentan; (b) en una corrida con diagnóstico firme la explicación lista sensores con aporte y frase en unidades físicas; (c) con diagnóstico `INCIERTO` se explican dos clases y `firme` es falso; (d) la Etapa 2 con familia distinta de LOCA se publica como `NO_APLICA` sin aportes; (e) con `usar_shap=False` todas las explicaciones son por oclusión; (f) con un fallo forzado de SHAP en un instante ese instante sale por oclusión con el motivo y los demás no se ven afectados; (g) la `clase_explicada` coincide con la que diagnostica la línea de tiempo en ese segundo; (h) las filas de la línea de tiempo de los instantes explicados tienen `explicado = verdadero` y las demás `falso`; (i) los valores citados coinciden con los datos de la corrida
- [ ] T012 Ejecutar las pruebas de T011 y comprobar que **fallan**
- [ ] T013 [US2] Crear `src/evaluacion_fase4/explicaciones.py`: `explicar_instantes(componentes, linea, usar_shap)` que llama a `explicar_etapa1` y `explicar_etapa2` de 015 en modo `auto` (la Etapa 2 con la familia que diagnostica el asistente), marca `explicado` en la línea de tiempo y devuelve las explicaciones, el recuento por método y los instantes omitidos; ejecutar las pruebas de T011 y comprobar que **pasan**

**Checkpoint**: cada instante explicado tiene su explicación asociada a la recomendación exacta.

---

## Phase 5: US3 — Resumen de resultados y metas (P1)

**Objetivo**: comparar con la clase real, declarar las metas y contrastar las alertas, también lo desfavorable.

- [ ] T014 [P] [US3] Crear `tests/evaluacion_fase4/unit/test_fase4_resumen.py` (`importorskip("torch")`): (a) por grupo (familia real × fase), `correcto + abstencion + error_confianza_alta` y `proc_coincide + proc_ninguno + proc_distinto` suman exactamente `segundos`; (b) los segundos 0 a 4 se informan aparte en `sin_diagnostico`; (c) las corridas inciertas (fase `sin_referencia`) se informan aparte y no entran en antes/desde la falla; (d) las metas `diagnostico_10s` y `atws_3s` coinciden con las de las funciones de 008 sobre las mismas probabilidades y la misma regla; (e) una meta no cumplida se publica con `cumple = false`, numerador y denominador; (f) `errores_confianza_alta` cuenta corridas sin ningún segundo con otra familia con p ≥ 0,80 en los 30 s siguientes a la falla (toda la corrida en NORM) y separa el subindicador de la rama de la Etapa 2; (g) el contraste de alertas da `aciertos`, `falsas_alarmas` y `omisiones` por corrida y tipo, con las curvas reales construidas a mano; (h) `alertas_antes_demanda` y las alertas en NORM son 0; (i) los conflictos regla–Etapa 1 se cuentan; (j) las proporciones llevan el número de corridas y el aviso de que son orientativas; (k) el resumen informa cuántas explicaciones se calcularon con SHAP y cuántas con oclusión (FR-011); (l) las metas declaran que se miden sobre la recomendación integrada y que `coincide_con_008` es verdadero
- [ ] T015 Ejecutar las pruebas de T014 y comprobar que **fallan**
- [ ] T016 [US3] Crear `src/evaluacion_fase4/resumen.py`: `resumir(componentes, linea, explicaciones)` con los indicadores por grupo, el resultado por corrida (incluida la primera recomendación correcta), la regla de ATWS (reconocidos, falsas alarmas, conflictos), las metas heredadas (reutilizando `tiempo_deteccion.evaluacion.resultados_por_corrida` y `tiempo_diagnostico`), el contraste de alertas con las curvas reales y la lista de limitaciones con su causa verificada o no (research.md §15); ejecutar las pruebas de T014 y comprobar que **pasan**

**Checkpoint**: el resumen es exacto, trazable a la línea de tiempo y declara lo que no se cumple.

---

## Phase 6: US5 — Salidas, comando, reproducibilidad y falla segura (P2)

**Objetivo**: publicar los ocho archivos de forma atómica y reproducible, y fallar sin dejar nada parcial.

- [ ] T017 [P] [US5] Crear `tests/evaluacion_fase4/unit/test_fase4_reporte.py`: (a) se construyen exactamente los ocho archivos de contracts/salidas.md; (b) las columnas de cada CSV son las del contrato y los decimales llevan 6 cifras; (c) el orden es determinista aunque las filas lleguen desordenadas; (d) el reporte y el JSON llevan `AVISO` y `AVISO_LIMITE`, y las limitaciones mencionan «pocas corridas», «sin validar», «redundantes» y «causal»; (e) una meta no cumplida y un resultado desfavorable figuran en el reporte con `no cumple`; (f) sin SHAP el reporte dice «SHAP no se usó» y `shap_disponible` es falso; (g) solo `tiempos.csv` cambia si cambian los tiempos
- [ ] T018 [P] [US5] Crear `tests/evaluacion_fase4/integration/test_fase4_cli.py` (`importorskip("torch")`, componentes y modelos sintéticos guardados en `tmp_path`, `cargar_componentes` y lectura de datos reemplazados con `monkeypatch`): (a) publica los ocho archivos y devuelve 0 con el reporte consultivo; (b) con `--sin-shap` todas las explicaciones son por oclusión y se declara; (c) con SHAP (`importorskip("shap")`) dos ejecuciones con la misma semilla son idénticas salvo `tiempos.csv`; (d) una corrida de prueba en entrenamiento → código 1, «FUGA DE DATOS» y sin carpeta de salida; (e) falta `modelos/estimador_termico` → código 1, mensaje con `entrenar-estimador-termico` y sin salida; (f) un fallo a mitad no deja archivos parciales; (g) sin PyTorch → código 3
- [ ] T019 [P] [US5] Crear `tests/evaluacion_fase4/integration/test_fase4_real.py` (se omite sin `IANUCLEAR_DATOS`, sin `PWR 3L` o sin `modelos/etapa1`, `etapa2` y `estimador_termico`): (a) 13 corridas × 300 = 3 900 filas de línea de tiempo; (b) en cada grupo los indicadores suman exactamente `segundos`; (c) las metas `diagnostico_10s` y `atws_3s` coinciden con `medir-tiempo-deteccion` sobre la prueba; (d) los valores citados en las explicaciones coinciden con los datos de la corrida; (e) en las corridas ATWS no hay `FR-S.1` antes del segundo de decisión de la regla; (f) no hay alertas en NORM ni antes de la demanda; (g) la evaluación completa tarda menos de 10 minutos (SC-008)
- [ ] T020 Ejecutar las pruebas de T017–T019 y comprobar que **fallan** (T019 se omite sin datos)
- [ ] T021 [P] [US5] Crear `src/evaluacion_fase4/reporte.py`: `construir_artefactos(componentes, linea, explicaciones, resumen)` con los ocho archivos del contrato (CSV con 6 decimales y orden determinista, JSON, reporte de texto con aviso y limitaciones, y `tiempos.csv` aparte)
- [ ] T022 [US5] Crear `src/evaluacion_fase4/cli.py`: `main(argv)` con `--origen`, `--modelos`, `--salida`, `--semilla` y `--sin-shap`; verifica PyTorch (código 3), carga y verifica componentes, arma línea de tiempo, explicaciones y resumen, y publica con `preparacion_datos.salida.publicar` (bytes UTF-8); mensajes en español y códigos de salida de contracts/cli.md; aviso si falta `shap`
- [ ] T023 [US5] Ejecutar las pruebas de T005, T008, T011, T014 y T017–T018 y comprobar que **pasan**; corregir lo que falle

**Checkpoint**: el comando completo funciona con datos y modelos sintéticos y falla de forma segura.

---

## Phase 7: US4 — Resultados con datos reales y documentación (P2)

**Objetivo**: ejecutar con los datos reales y documentar resultados y limitaciones con las cifras del reporte.

- [ ] T024 [US4] Entrenar los modelos que falten (`entrenar-estimador-termico` y, si el reparto cambió, `entrenar-etapa1` y `entrenar-etapa2`) y ejecutar `evaluar-fase4` con los datos reales de PWR 3L; comprobar que dos ejecuciones dan los mismos archivos salvo `tiempos.csv` y anotar el tiempo total (SC-008, meta < 10 minutos); corregir con `Causa: defecto` cualquier defecto que aparezca con datos reales
- [ ] T025 [US4] Revisar el reporte generado y anotar con honestidad (también lo desfavorable) los resultados en la sección «Resultados con datos reales» de `quickstart.md`, con las definiciones de cada meta; comprobar a mano, en al menos una corrida de cada clase, que los conteos del resumen coinciden con la línea de tiempo y que los valores citados en las explicaciones coinciden con los datos (SC-005), y anotar qué corridas se revisaron
- [ ] T026 [P] [US4] Añadir al `README.md` la sección «Evaluación integrada de la Fase 4 (funcionalidad 016)» con el comando, las salidas, los resultados principales (cifras del reporte), las limitaciones y el aviso consultivo (la recomendación no sustituye la regla de ATWS ni al operador)
- [ ] T027 [P] [US4] Crear `ENTREGABLES-016.md` con el formato de los entregables anteriores: qué se pidió, decisiones, fases de Spec Kit, qué se construyó, resultados con el dataset real, métricas de la iteración (sesiones con el modelo, puntos de tarea, líneas, tiempos; indicando los datos no registrados) y estado de Git; lleva el aviso consultivo y las cifras deben coincidir con el reporte
- [ ] T028 [US4] Comprobar que las cifras del README, del entregable y del `quickstart.md` coinciden con `resumen.json` y `reporte.txt` de la ejecución real (FR-023)

---

## Phase 8: Polish y cierre

- [ ] T029 Ejecutar toda la suite (`pytest`) con y sin `IANUCLEAR_DATOS`, marcar las tareas como completadas y cerrar la sesión de métricas con `speckit-metricas-cerrar` registrando el modelo

---

## Dependencies & Execution Order

- **Setup (T001–T003)** → **Foundational (T004–T007)** → historias.
- **US1 (T008–T010)** necesita los componentes (T007); **US2 (T011–T013)** necesita la línea de tiempo (T010); **US3 (T014–T016)** necesita la línea de tiempo y las explicaciones (T010, T013).
- **US5 salidas (T017–T023)** necesita US1–US3; **US4 (T024–T028)** necesita el comando (T022) y los modelos entrenados; **Polish (T029)** al final.
- Pruebas antes que código dentro de cada historia: T008 antes de T010, T011 antes de T013, T014 antes de T016 y T017–T019 antes de T021–T022.

## Parallel Opportunities

- T002 y T003; T005 con T004 ya hecho; T017, T018 y T019; T021; T026 y T027.

## Implementation Strategy

1. **MVP**: Setup, Foundational y US1 dan la línea de tiempo integrada y causal.
2. Añadir US2 (explicaciones) y US3 (resumen y metas); luego las salidas y el comando (US5).
3. Ejecutar con los datos reales y documentar (US4) solo con las cifras del reporte generado.
4. Cierre: suite completa y sesión de métricas.
