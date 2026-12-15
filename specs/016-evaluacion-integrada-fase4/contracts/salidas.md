# Contrato de salidas de `evaluar-fase4`

Se publican juntos, de forma atómica, en `--salida`. El aviso consultivo va en `reporte.txt`, en `resumen.json`, en `explicaciones.json` y en la primera fila de cada corrida de `linea_tiempo.csv` y de cada frase de `explicaciones.csv`.

| Archivo | Contenido |
|---|---|
| `linea_tiempo.csv` | Una fila por corrida de prueba y segundo (13 × 300 = 3 900 con los datos actuales). Columnas de [data-model.md](../data-model.md) «Registro de línea de tiempo» |
| `explicaciones.csv` | Una fila por instante explicado × clase explicada × sensor principal: `corrida, clase_real, instante_s, etapa, diagnostico, firme, clase_explicada, metodo, motivo_metodo, rango, sensor, aporte, frase, aviso`; una fila con `rango = 0` si ningún sensor se destaca |
| `explicaciones.json` | Las explicaciones completas (aportes de todos los sensores, valor base, probabilidad, frases) y el recuento por método |
| `resumen_familias.csv` | Un grupo por fila: familia real × fase, con los indicadores de diagnóstico y de procedimiento |
| `alertas.csv` | Una fila por corrida y tipo: aciertos, falsas alarmas y omisiones frente a las curvas reales |
| `resumen.json` | Configuración (semilla, versión de `shap` o su ausencia, límites térmicos, instantes), resultado por corrida, indicadores, regla de ATWS, metas con definición, numerador y denominador, conflictos regla–Etapa 1, limitaciones y aviso |
| `reporte.txt` | Resumen legible: qué recomienda el asistente por clase, metas cumplidas y no cumplidas, contraste de alertas, métodos de explicación, limitaciones y aviso consultivo |
| `tiempos.csv` | Por etapa y componente: n, mediana y percentil 95 en segundos (único archivo excluido de la comparación de determinismo) |

## Reglas

- Los decimales se escriben con un formato fijo (6 decimales); el orden de filas es determinista (corrida, segundo, rango).
- Las metas se publican como `cumple = true/false/sin datos`, siempre con su definición, numerador y denominador, y también cuando no se cumplen.
- Los resultados desfavorables (diagnósticos `INCIERTO`, Etapa 2 que no actúa, falsas alarmas de alerta, conflictos regla–Etapa 1) se publican con el mismo detalle que los favorables.
- `resumen.json` declara las limitaciones aplicables y marca cuáles tienen causa verificada.
- Con `--sin-shap` o sin la biblioteca, todas las explicaciones son por oclusión y `resumen.json` y el reporte lo indican (`shap_disponible = false`).
- Las cifras del README y del entregable salen de `resumen.json` y `reporte.txt` de la ejecución con los datos reales.
