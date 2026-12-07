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

Ejecución del 2026-12-06 con PWR 3L, semilla 42, 20 épocas y 5 particiones. Duró 736 s (12,3 min) en CPU. Una segunda ejecución (1 019 s, compartiendo la CPU con la suite de pruebas) dio `particiones.csv` idéntico salvo la columna `segundos`, y `resumen.csv` y `prueba.csv` idénticos (SC-004).

**Datos**

- Reparto 63/15/13.
- Las particiones evalúan 16, 17, 15, 15 y 15 corridas.
- Filas a plena potencia por partición: 1 016, 1 524, 824, 513 y 1 656.
- 65 evaluaciones, ninguna fallida (SC-001).

**Resumen.** Error combinado: media entre particiones ± error estándar (EE).

| Configuración | Parámetros | Plena potencia | Global | MAE DNBR plena | MAE PCT plena |
|---|---|---|---|---|---|
| **256x5 (elegida)** | 297 218 | 0,667 ± 0,201 | 0,069 ± 0,020 | 0,039 | 1,85 °C |
| 32x6 | 9 538 | 1,151 ± 0,566 | 0,057 ± 0,005 | 0,031 | 2,95 °C |
| 32x3 | 6 370 | 1,273 ± 0,642 | 0,072 ± 0,009 | 0,053 | 3,09 °C |
| 64x3 | 16 834 | 1,340 ± 0,510 | 0,068 ± 0,012 | 0,045 | 3,79 °C |
| 10x6 (referencia) | 1 882 | 1,392 ± 0,828 | 0,071 ± 0,006 | 0,037 | 3,33 °C |
| 128x5 | 83 074 | 1,631 ± 0,929 | **0,055 ± 0,010** | 0,033 | 4,09 °C |
| 256x6 | 363 010 | 1,751 ± 0,818 | 0,065 ± 0,012 | 0,060 | 4,63 °C |
| 64x5 | 25 154 | 2,170 ± 1,069 | 0,066 ± 0,011 | 0,054 | 5,79 °C |
| 128x3 | 50 050 | 2,207 ± 1,598 | 0,075 ± 0,027 | 0,056 | 4,70 °C |
| 128x6 | 99 586 | 2,237 ± 1,779 | 0,056 ± 0,012 | 0,029 | 4,68 °C |
| 256x3 | 165 634 | 2,604 ± 1,813 | 0,073 ± 0,021 | 0,078 | 5,41 °C |
| 64x6 | 29 314 | 2,807 ± 1,944 | 0,070 ± 0,010 | 0,038 | 6,54 °C |
| 32x5 | 8 482 | 3,051 ± 2,418 | 0,061 ± 0,007 | 0,041 | 6,37 °C |

**Elección (regla de un error estándar)**

- La mejor en plena potencia es 256x5, con umbral 0,868. Es la única candidata, así que se elige **256x5**.
- Por error global se elegiría 128x5. Elegir solo por el error global habría tomado una red con un error en plena potencia 2,4 veces mayor.

**Frente a la referencia 10x6**

- 256x5 mejora el error combinado en plena potencia en 0,725 (EE 0,641). Supera un error estándar, pero por poco.
- En global, la diferencia de 256x5 es 0,002 (EE 0,017), así que no hay mejora.
- Ninguna otra configuración supera a la referencia en plena potencia por más de un error estándar.

**Prueba (una sola evaluación, 13 corridas)**

| Modelo | MAE DNBR plena | MAE PCT plena | R² global DNBR / PCT | Combinado plena / global |
|---|---|---|---|---|
| 256x5 | 0,048 | 1,31 °C | 0,987 / 0,997 | 0,469 / 0,038 |
| 10x6 | 0,032 | 2,86 °C | 0,961 / 0,992 | 0,793 / 0,052 |

**Lectura honesta**

- En plena potencia, la PCT varía muy poco: σ ≈ 2 °C, y 0,9 °C en la partición 1. Por eso el MAE de PCT, normalizado por esa σ, domina el error combinado.
- La partición 1 multiplica el error de todas las configuraciones. Por ejemplo, la referencia tiene 4,69 en esa partición y menos de 0,75 en las demás.
- El R² de PCT dentro de la región es negativo en prueba porque la varianza es casi nula. No indica un mal ajuste: el MAE es 1–3 °C.
- El orden de las configuraciones no sigue el tamaño. Las diferencias entre la mayoría son menores que su dispersión entre particiones, y cada configuración se entrena con una sola semilla.
- La ventaja de 256x5 sobre la referencia es real según la regla, pero pequeña frente al ruido. En prueba, la referencia tiene menor MAE de DNBR en plena potencia y 256x5 menor MAE de PCT.
