# Quickstart: búsqueda del tamaño de la red FNN-SELU (012)

## Requisitos

- Entorno del proyecto con el extra `modelo` (PyTorch, CPU basta):

  ```powershell
  uv pip install -e ".[dev,modelo]" --python .venv\Scripts\python.exe
  ```

- Carpeta PWR 3L (solo lectura), por ejemplo `D:/Personal/IANuclear/PWR 3L`.

## Ejecutar

```powershell
.venv\Scripts\buscar-tamano-fnn.exe --origen "D:/Personal/IANuclear/PWR 3L" --salida resultados_busqueda_fnn
```

Imprime el reporte y publica en `resultados_busqueda_fnn/`: `busqueda.json`, `particiones.csv`, `resumen.csv`, `prueba.csv` y `reporte.txt` ([contracts/salidas.md](contracts/salidas.md)).

## Validar

1. **Pruebas**: `.venv\Scripts\python.exe -m pytest tests/busqueda` (las reales se omiten sin `IANUCLEAR_DATOS`).
2. **Pruebas con datos reales**: `$env:IANUCLEAR_DATOS = "D:/Personal/IANuclear"; .venv\Scripts\python.exe -m pytest tests/busqueda/integration/test_busqueda_real.py`.
3. **Sin fuga**: en `busqueda.json`, ninguna corrida de `datos.particiones[*].evaluacion` es de prueba y cada grupo aparece en una sola partición (SC-002).
4. **Cobertura**: `particiones.csv` tiene 13 × 5 = 65 filas (SC-001).
5. **Elección**: `reporte.txt` nombra la elegida, la regla, la elegida por error global y la comparación con 10 × 6 (SC-003).
6. **Reproducibilidad**: ejecutar dos veces en carpetas distintas y comparar `particiones.csv`, sin la columna `segundos` (SC-004).
7. **Tiempo**: la ejecución completa tarda menos de 30 minutos (SC-005).

## Resultados con datos reales

Se completan tras `/speckit-implement`.
