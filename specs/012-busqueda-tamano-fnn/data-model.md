# Data Model: Búsqueda del tamaño de la red FNN-SELU (012)

## Configuracion

| Campo | Tipo | Regla |
|---|---|---|
| `nombre` | str | `"<ancho>x<profundidad>"`, p. ej. `"128x5"`; referencia `"10x6"` |
| `ancho` | int | {32, 64, 128, 256}, o 10 en la referencia |
| `profundidad` | int | {3, 5, 6} capas ocultas, o 6 en la referencia |
| `referencia` | bool | `True` solo en la red de Qi Lu et al.; no puede ser elegida |
| `parametros` | int | Σ (entradas·salidas + salidas) de cada capa lineal; con 130 entradas y 2 salidas |

Orden: las 12 de la cuadrícula por ancho y profundidad crecientes, y la referencia al final.

## Particion

| Campo | Tipo | Regla |
|---|---|---|
| `indice` | int | 0…k−1 |
| `entrenamiento` | list[str] | ids de corrida; los grupos de las demás particiones |
| `evaluacion` | list[str] | ids de corrida de sus grupos |
| `grupos_evaluacion` | list[str] | claves de grupo de 004 |

Invariantes: `entrenamiento ∩ evaluacion = ∅`; ningún grupo con corridas en ambos; la unión de las `evaluacion` es exactamente el conjunto de corridas de entrenamiento y validación de 004; ninguna corrida de prueba. Violaciones → `ErrorFuga`.

## Muestras de una corrida (`caracteristicas.py`)

- `entradas(corrida) → float[300, 130]`: bloques [Δ, media, máx, mín, desv] de las 26 variables medibles, Δ = x(t) − x(0); acumulados en [0, t].
- `objetivos(corrida) → float[300, 2]`: [clip(DNBR, 1, 5), TPCT].
- `plena_potencia(corrida) → bool[300]`: `PWNT(t) ≥ 0,98 · PWNT(0)`.

## Escalador

`media_x`, `desv_x` (mín. 10⁻²), `media_y`, `desv_y` (+10⁻⁶): ajustados con las filas de las corridas de entrenamiento. Entradas escaladas recortadas a [−10, 10]. Las predicciones se devuelven en unidades físicas con el DNBR acotado a [1, 5].

## ResultadoParticion

| Campo | Tipo |
|---|---|
| `configuracion`, `particion` | str, int |
| `estado` | `"completado"` o `"fallido"` (pérdida o predicción no finita) |
| `filas` | {`plena`: int, `global`: int} de evaluación |
| `metricas` | {región: {objetivo: {`mae`, `rmse`, `r2`}}}; región ∈ {`plena`, `global`}, objetivo ∈ {`dnbr`, `pct`}; `None` si la región no tiene filas |
| `escala` | {región: {objetivo: σ del entrenamiento}} |
| `error_combinado` | {región: float o `None`} |
| `segundos` | float, tiempo de entrenamiento (no entra en la comparación de reproducibilidad) |

## ResumenConfiguracion

`configuracion`, `parametros`, `particiones_completadas`, por región y objetivo la media y la desviación de MAE, RMSE y R²; `error_combinado` {región: {`media`, `desv`, `error_estandar`}}; `frente_a_referencia` {región: {`diferencia_media`, `error_estandar`, `mejora_significativa`}} (vacío en la referencia).

## Eleccion

| Campo | Regla |
|---|---|
| `elegida` | nombre según la regla de un error estándar (FR-008) |
| `mejor_plena` | configuración de menor error combinado en plena potencia |
| `umbral` | media del mejor + su error estándar |
| `candidatas` | nombres dentro del umbral |
| `por_error_global` | configuración de menor error combinado global |
| `coincide_con_global` | bool |
| `referencia_igual_o_mejor` | bool: la referencia no es peor que la elegida en plena potencia |

## EvaluacionPrueba

Para la elegida y la referencia, entrenadas con las 78 corridas: `metricas`, `filas`, `error_combinado` (σ de esas 78 corridas) y `corridas` (ids de prueba). Se calcula una sola vez, después de `Eleccion`.
