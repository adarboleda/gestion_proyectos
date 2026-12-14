# Plan de implementación: Latencia extremo a extremo del ciclo PWR 3L

**Rama**: `013-latencia-extremo-a-extremo` (desde `main`, `dec4c34`)
**Especificación**: [spec.md](spec.md)
**Reconstruido a posteriori**: el código se escribió antes que este plan. Las decisiones de abajo describen lo que se implementó.

## Contexto técnico

- Python 3.12 (el proyecto pide ≥ 3.11), PyTorch CPU, numpy.
- Reutiliza módulos ya en `main`: `clasificador_etapa1`, `clasificador_etapa2`, `estimador_termico` (012) y `preparacion_pwr3l` (lectura de corridas).
- Sin GPU; el hardware se registra con `detectar_hardware` de `estimador_termico.entrenamiento`.

## Decisiones

1. **Medición por etapa dentro de un ciclo**: cada instante ejecuta el mismo camino que el uso real, con cronómetros alrededor de cada etapa. Así no se mide un camino distinto solo para la latencia.
2. **Etapa 2 con canales reales**: los canales PWR/PWNT no están entre las 26 variables de `X_test.npy`, así que se leen de las corridas crudas con `cargar_corridas` y `canales_corrida`, igual que en 009.
3. **Solo corridas con canales**: la medición de Etapa 2 se limita a las corridas de prueba de rama (LOCA, LOCAC, ATWS, TRIP_OK). Las NORM quedan fuera y se declara.
4. **Peor caso separado**: `diagnostico_etapa2_peor_caso` fuerza LOCA en cada instante y no entra en el total, porque en el flujo real la Etapa 2 casi nunca se ejecuta.
5. **Calentamiento**: un ciclo previo descartado evita que la primera llamada (carga de caché y reserva de memoria) sesgue la estadística.
6. **Funciones sin rutas**: `medicion.py` recibe objetos ya cargados; `cli.py` se encarga de rutas, carga y publicación. Así las pruebas usan modelos pequeños sin depender de archivos.

## Estructura

```text
src/latencia_extremo/
  config.py       etapas, percentiles, peor caso
  medicion.py     resumir, medir_ciclo, medir_corridas
  cli.py          comando medir-latencia, validación, publicación
  __main__.py     python -m latencia_extremo
tests/latencia_extremo/
  test_latencia_medicion.py   percentiles, cuatro etapas, equivalencia con estimar, conteo de instantes
  test_latencia_cli.py        error de código 1 cuando faltan modelos
resultados_latencia/          salida (regenerable; ver nota de .gitignore)
```

## Verificación

- Pruebas del módulo: 5 pasadas.
- Suite completa del repositorio en la rama: 476 pasadas, 0 fallos.
- Medición real: 1.776 instantes en 6 corridas de prueba con canales, en la misma PC.

## Riesgos y límites

- La medición es de cómputo, no de precisión, y en CPU de escritorio.
- Un cambio en los modelos o en el número de núcleos cambia los tiempos; el reporte registra la ficha de hardware para que la comparación sea honesta.
