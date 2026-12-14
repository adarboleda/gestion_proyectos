# Contrato: comando `explicar-diagnostico` y API de explicación

## Comando

```text
explicar-diagnostico [--origen RUTA] [--etapa1 RUTA] [--etapa2 RUTA] [--salida RUTA]
                     [--semilla N] [--sin-shap]
```

| Opción | Por defecto | Significado |
|---|---|---|
| `--origen` | carpeta PWR 3L por defecto de 002 | Datos de PWR 3L (solo lectura) |
| `--etapa1` | `modelos/etapa1` | Carpeta con `modelo.pt` y `modelo.json` de 005 |
| `--etapa2` | `modelos/etapa2` | Carpeta con `modelo.pt` y `modelo.json` de 009 |
| `--salida` | `resultados_explicabilidad` | Carpeta donde se publican las salidas |
| `--semilla` | 42 | Semilla de SHAP y de los sorteos de azar |
| `--sin-shap` | desactivado | Fuerza el respaldo por oclusión (sin contraste con SHAP) |

**Códigos de salida**: 0 correcto; 1 error de datos, de modelos guardados o de fuga; 3 falta PyTorch.

**Comportamiento**: carga los modelos guardados, verifica que las corridas de prueba no estén en entrenamiento ni validación, calcula la referencia con las corridas NORM de entrenamiento, explica cada diagnóstico de prueba con SHAP y con oclusión (solo oclusión con `--sin-shap` o si falta `shap`) y publica las salidas de [salidas.md](salidas.md) de forma atómica. Imprime el reporte con el aviso consultivo. Si falta `shap`, lo dice y sigue por oclusión.

## API

```python
from explicabilidad.explicador import explicar_etapa1, explicar_etapa2

explicar_etapa1(clasificador, serie, referencia, *, metodo="auto", k=3, semilla=42) -> dict
explicar_etapa2(clasificador, serie, familia_etapa1, referencia, *, metodo="auto", k=1, semilla=42) -> dict
```

- `serie`: Etapa 1, `(T, 26)` sin escalar hasta el instante actual; Etapa 2, `(T, 2)` de PWR y PWNT sin escalar desde `t = 0`.
- `metodo`: `"auto"` (SHAP con respaldo), `"shap"`, `"oclusion"` o `"ambos"` (calcula los dos y añade el acuerdo).
- Devuelve el diccionario de «Explicación» de [data-model.md](../data-model.md), con el aviso consultivo.
- Errores: `ValueError` con mensaje en español si la serie tiene forma o valores inválidos; si `metodo="shap"` y SHAP no está disponible, `RuntimeError` (con `"auto"` nunca falla por eso).
