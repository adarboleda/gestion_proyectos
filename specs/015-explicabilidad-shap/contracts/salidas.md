# Contrato de salidas de `explicar-diagnostico`

Se publican juntos, de forma atómica, en `--salida`. El aviso consultivo va en `reporte.txt`, en `explicabilidad.json` y en cada frase de `explicaciones.csv`; los demás CSV son tablas numéricas sin texto libre.

| Archivo | Contenido |
|---|---|
| `explicaciones.csv` | Una fila por diagnóstico × método × sensor principal: `etapa, corrida, clase_real, instante_s, diagnostico, clase_explicada, metodo, motivo_metodo, rango, sensor, aporte, frase` |
| `resumen_sensores.csv` | Por `etapa, familia_real, metodo, sensor`: veces entre los primeros, de cuántos diagnósticos, frecuencia y aporte medio |
| `fidelidad.csv` | Por `etapa, metodo, familia_real`: diagnósticos, caída media al ocluir los señalados, caída media al azar, fracción que supera al azar |
| `acuerdo.csv` | Por `etapa, familia_real`: diagnósticos, coincidencia media de los primeros sensores y correlación de Spearman media |
| `explicabilidad.json` | Configuración (semilla, referencia, instantes, k, versión de `shap` o su ausencia), tablas anteriores, errores de SHAP registrados, limitaciones y aviso |
| `reporte.txt` | Resumen legible: qué sensores explican cada familia, fidelidad, acuerdo, limitaciones y aviso consultivo |
| `tiempos.csv` | Por `etapa, metodo`: n, mediana y percentil 95 en segundos (excluido de la comparación de determinismo) |

## Reglas

- Los números se escriben con un formato fijo (6 decimales); el orden de filas es determinista (etapa, corrida, instante, método, rango).
- Las frases son texto en español con unidades del catálogo.
- `explicabilidad.json` declara las limitaciones aplicables: sensores redundantes, sensores sin unidad, corridas de prueba pocas (13) y que la explicación no es causal.
- Con `--sin-shap` o sin la biblioteca, `acuerdo.csv` queda con las filas en blanco y el JSON lo indica; el resto se publica igual.
