# Contrato: comando `buscar-tamano-fnn`

```text
buscar-tamano-fnn [--origen RUTA] [--salida RUTA] [--semilla N] [--epocas N] [--particiones K]
python -m busqueda_fnn [mismas opciones]
```

| Opción | Por defecto | Significado |
|---|---|---|
| `--origen` | `../IA-Nuclear/PWR 3L` | Carpeta PWR 3L (solo lectura) |
| `--salida` | `resultados_busqueda_fnn` | Carpeta de resultados |
| `--semilla` | `42` | Semilla del reparto (004), de las particiones y de los entrenamientos |
| `--epocas` | `20` | Épocas de cada entrenamiento (igual para todas las configuraciones) |
| `--particiones` | `5` | Número de particiones de la validación cruzada (≥ 2) |

La cuadrícula (anchos {32, 64, 128, 256} × profundidades {3, 5, 6}) y la referencia (10 × 6) son fijas (`config.py`).

## Flujo

cargar corridas → reparto + verificación de fuga (004) → particiones de entrenamiento + validación y su verificación → 13 configuraciones × K particiones → resumen y elección (un error estándar) → entrenar la elegida y la referencia con entrenamiento + validación → evaluar una vez en prueba → publicar → imprimir el reporte. Imprime el avance por configuración en la salida de error.

## Códigos de salida

| Código | Significado | Efecto en `--salida` |
|---|---|---|
| 0 | Búsqueda completa (aunque alguna configuración haya fallado en alguna partición) | Resultados publicados |
| 1 | Error de datos, fuga en el reparto o las particiones, argumentos inválidos (K < 2, épocas < 1, menos grupos que K en una familia) o ninguna configuración de la cuadrícula completó todas las particiones | Sin cambios |
| 3 | PyTorch no está instalado | Sin cambios |

## Salida estándar

`reporte.txt` (ver [salidas.md](salidas.md)).
