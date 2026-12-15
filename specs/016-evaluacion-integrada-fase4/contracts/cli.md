# Contrato: comando `evaluar-fase4`

## Comando

```text
evaluar-fase4 [--origen RUTA] [--modelos RUTA] [--salida RUTA] [--semilla N] [--sin-shap]
```

| Opción | Por defecto | Significado |
|---|---|---|
| `--origen` | carpeta PWR 3L por defecto de 002 | Datos de PWR 3L (solo lectura) |
| `--modelos` | `modelos` | Carpeta con `etapa1/`, `etapa2/` y `estimador_termico/` (cada una con `modelo.pt` y `modelo.json`) |
| `--salida` | `resultados_evaluacion_fase4` | Carpeta donde se publican las salidas |
| `--semilla` | 42 | Semilla del reparto sin fuga y de SHAP; debe ser la de los modelos |
| `--sin-shap` | desactivado | Explica solo por oclusión (el respaldo) |

Equivalente: `python -m evaluacion_fase4`.

**Códigos de salida**: 0 correcto; 1 error de datos, de modelos guardados o de fuga; 3 falta PyTorch.

**Comportamiento**:

1. Carga las corridas, reconstruye el reparto sin fuga (004) y verifica los tres modelos guardados contra él (research §6).
2. Calibra la regla de ATWS solo con entrenamiento y obtiene el instante de la falla y el inicio del evento de cada corrida de prueba.
3. Arma la línea de tiempo segundo a segundo de cada corrida de prueba (Etapa 1, Etapa 2, regla, procedimiento y alertas).
4. Calcula las explicaciones en los instantes fijos, con SHAP y respaldo por oclusión.
5. Resume, evalúa las metas y contrasta las alertas con las curvas reales.
6. Publica los ocho archivos de [salidas.md](salidas.md) de forma atómica e imprime el reporte con el aviso consultivo.

**Errores** (mensaje en español en la salida de error, código 1, nada publicado):

| Situación | Mensaje debe contener |
|---|---|
| Falta un modelo | qué modelo falta y el comando para obtenerlo (`entrenar-etapa1`, `entrenar-etapa2`, `entrenar-estimador-termico`) |
| El modelo no corresponde al reparto | «regenere el modelo» |
| Corrida de prueba en entrenamiento o validación | «FUGA DE DATOS» |
| Datos ilegibles o sin corridas usables | el archivo y el motivo |

Si falta `shap`, el comando avisa en la salida de error y sigue por oclusión (no es un error). Si falta PyTorch, devuelve 3.

## API

```python
from evaluacion_fase4.componentes import cargar_componentes
from evaluacion_fase4.linea_tiempo import armar_linea_tiempo
from evaluacion_fase4.explicaciones import explicar_instantes
from evaluacion_fase4.resumen import resumir
from evaluacion_fase4.reporte import construir_artefactos

c = cargar_componentes(origen, modelos, semilla)           # verifica fuga; lanza ErrorFuga o ErrorModelo
filas = armar_linea_tiempo(c)                              # una lista de registros por corrida de prueba
expl = explicar_instantes(c, filas, usar_shap=True)        # explicaciones en los instantes fijos
resumen = resumir(c, filas, expl)                          # indicadores, metas y contraste de alertas
archivos = construir_artefactos(c, filas, expl, resumen)   # dict nombre -> texto
```

- Todas las funciones son puras salvo `cargar_componentes` (lee archivos).
- `armar_linea_tiempo` usa en el segundo `t` solo datos hasta `t`.
