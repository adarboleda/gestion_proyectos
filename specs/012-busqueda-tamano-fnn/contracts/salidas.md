# Contrato: salidas de `buscar-tamano-fnn`

Todas se publican juntas en `--salida` (o ninguna). Aviso común:

> AVISO: análisis consultivo para elegir el tamaño de un estimador del margen térmico. No es una herramienta de operación ni sustituye los sistemas de protección de la planta.

Los CSV usan coma como separador, punto decimal, UTF-8, y su primera línea es `# aviso: <aviso>`.

## `busqueda.json`

```json
{
  "aviso": "...",
  "definiciones": {
    "region_plena": "segundos con PWNT >= 0.98 * PWNT(t=0) de la corrida",
    "objetivos": {"dnbr": "DNBR acotado a [1, 5]", "pct": "TPCT en °C"},
    "entradas": "26 variables medibles: x(t) - x(0) y media, máximo, mínimo y desviación acumulados en [0, t]",
    "mae": "...", "rmse": "...", "r2": "...",
    "error_combinado": "(MAE_dnbr/σ_dnbr + MAE_pct/σ_pct)/2, σ del objetivo en la región en el entrenamiento",
    "error_estandar": "desviación muestral entre particiones / sqrt(K)",
    "regla_eleccion": "un error estándar en plena potencia; desempate por error combinado global y luego menos parámetros"
  },
  "configuracion": {"semilla": 42, "particiones": 5, "epocas": 20, "tasa_aprendizaje": 0.0003, "lote": 256,
                     "umbral_plena": 0.98, "limites_dnbr": [1, 5], "anchos": [32, 64, 128, 256],
                     "profundidades": [3, 5, 6], "referencia": {"ancho": 10, "profundidad": 6}},
  "datos": {"corridas": {"train": 63, "val": 15, "test": 13},
            "particiones": [{"indice": 0, "evaluacion": ["R.."], "grupos_evaluacion": ["..."],
                             "entrenamiento_n": 62, "filas": {"plena": 0, "global": 0}}]},
  "resultados": [{"configuracion": "32x3", "particion": 0, "estado": "completado", "...": "ResultadoParticion"}],
  "resumen": [{"configuracion": "32x3", "...": "ResumenConfiguracion"}],
  "eleccion": {"elegida": "...", "mejor_plena": "...", "umbral": 0.0, "candidatas": [], "por_error_global": "...",
               "coincide_con_global": true, "referencia_igual_o_mejor": false},
  "prueba": {"corridas": ["R.."], "modelos": [{"configuracion": "...", "metricas": {}, "filas": {}, "error_combinado": {}}]}
}
```

Los números se redondean a 6 decimales, salvo `segundos` (2).

## `particiones.csv`

Una fila por configuración y partición (13 × K):

`configuracion,ancho,profundidad,referencia,parametros,particion,estado,filas_plena,filas_global,mae_dnbr_plena,rmse_dnbr_plena,r2_dnbr_plena,mae_pct_plena,rmse_pct_plena,r2_pct_plena,mae_dnbr_global,rmse_dnbr_global,r2_dnbr_global,mae_pct_global,rmse_pct_global,r2_pct_global,error_combinado_plena,error_combinado_global,segundos`

## `resumen.csv`

Una fila por configuración (13), ordenadas por `error_combinado_plena_media`:

`configuracion,ancho,profundidad,referencia,parametros,particiones_completadas,error_combinado_plena_media,error_combinado_plena_desv,error_combinado_plena_ee,error_combinado_global_media,error_combinado_global_desv,error_combinado_global_ee,mae_dnbr_plena_media,mae_pct_plena_media,mae_dnbr_global_media,mae_pct_global_media,r2_dnbr_global_media,r2_pct_global_media,dif_ref_plena,ee_dif_ref_plena,mejora_ref_plena,dif_ref_global,ee_dif_ref_global,mejora_ref_global,candidata,elegida`

## `prueba.csv`

Una fila por modelo final (elegida y referencia):

`configuracion,parametros,filas_plena,filas_global,mae_dnbr_plena,rmse_dnbr_plena,r2_dnbr_plena,mae_pct_plena,rmse_pct_plena,r2_pct_plena,mae_dnbr_global,rmse_dnbr_global,r2_dnbr_global,mae_pct_global,rmse_pct_global,r2_pct_global,error_combinado_plena,error_combinado_global`

## `reporte.txt`

1. Aviso consultivo.
2. Datos: corridas por conjunto, particiones (corridas y filas de plena potencia de cada una).
3. Tabla resumen por configuración (error combinado en plena potencia y global con su error estándar, MAE de DNBR y PCT en plena potencia, parámetros), ordenada por error en plena potencia; marca de candidatas y elegida.
4. Elección: regla, mejor en plena potencia, umbral, candidatas, elegida, la que elegiría el error global y si coinciden.
5. Referencia: diferencia de cada configuración frente a 10 × 6 y si la mejora supera un error estándar; si la referencia es igual o mejor que la elegida, se dice explícitamente.
6. Prueba (una sola evaluación): métricas de la elegida y la referencia, con la advertencia de que 13 corridas dan mucha incertidumbre.
7. Configuraciones o particiones fallidas, si hay.
