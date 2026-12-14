# Tareas: Latencia extremo a extremo del ciclo PWR 3L (KAN-31)

**Entrada**: [plan.md](plan.md) y [spec.md](spec.md)
**Nota**: lista reconstruida a posteriori. Todas las tareas marcadas ya están hechas en la rama `013-latencia-extremo-a-extremo` (commit `ffec05b`, más el commit de reconstrucción).

## Fase 1: Preparación

- [X] T001 Crear la rama `013-latencia-extremo-a-extremo` desde `origin/main`
- [X] T002 Entrenar el estimador térmico con el CLI de 012 en `modelos/estimador_termico` (carpeta ignorada)
- [X] T003 Añadir el comando `medir-latencia` a `pyproject.toml`

## Fase 2: Pruebas primero

- [X] T004 Crear `tests/latencia_extremo/test_latencia_medicion.py` con percentiles, cuatro etapas, equivalencia con `estimar` y conteo de instantes; confirmar que fallan
- [X] T005 Crear `tests/latencia_extremo/test_latencia_cli.py` con error de código 1 cuando faltan modelos

## Fase 3: Implementación

- [X] T006 Crear `src/latencia_extremo/config.py` con etapas, percentiles y peor caso
- [X] T007 Crear `src/latencia_extremo/medicion.py` con `resumir`, `medir_ciclo` y `medir_corridas`
- [X] T008 Crear `src/latencia_extremo/cli.py` con validación de modelos y datos, carga de canales reales y publicación de `latencia.json` y `latencia.txt`
- [X] T009 Crear `src/latencia_extremo/__init__.py` y `__main__.py`
- [X] T010 Corregir las pruebas y el CLI tras el primer resultado (6 capas ocultas, clave de hardware, filtrado de ramas, carga con `cargar_corridas`)

## Fase 4: Medición y verificación

- [X] T011 Ejecutar la medición real sobre el conjunto de prueba y publicar `resultados_latencia/`
- [X] T012 Ejecutar las pruebas del módulo (5 pasadas)
- [X] T013 Ejecutar la suite completa del repositorio (476 pasadas, 0 fallos)

## Fase 5: Cierre

- [X] T014 Reconstruir esta especificación, el plan y las tareas (`specs/013-latencia-extremo-a-extremo/`)
- [X] T015 Sacar `resultados_latencia/` del control de versiones y añadirlo a `.gitignore`
- [ ] T016 Abrir el PR de `013-latencia-extremo-a-extremo` hacia `main`
- [ ] T017 Registrar las sesiones de `speckit-metricas` de esta funcionalidad
