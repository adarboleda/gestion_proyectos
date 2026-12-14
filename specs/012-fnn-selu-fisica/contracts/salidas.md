# Contrato de Salidas: `src/estimador_termico/`

## 1. Artefactos Publicados en `--salida`

1. `modelo.pt`: `state_dict` de `FNNSELUTermica` en formato PyTorch compatible con `torch.load(..., weights_only=True)`.
2. `modelo.json`: configuración completa, escaladores `x` e `y`, historial con `duracion_s` por época, resumen `tiempos` y ficha `hardware`.
3. `reporte.json`: métricas de evaluación física en `validacion` y `prueba`, desglose `por_clase` y `por_corrida`, `tiempos`, `hardware` y `aviso`.
4. `reporte.txt`: reporte legible con resumen de hardware, tiempos, métricas de `DNBR` (global y región `< 5.0`) y `PCT`, conteo de valores negativos y aviso consultivo.

---

## 2. API de Inferencia Consultiva (`estimador_termico.prediccion`)

```python
from estimador_termico.prediccion import cargar

estimador = cargar("modelos/estimador_termico")
resultado = estimador.estimar(serie_entrada)  # np.ndarray de forma (T, 26)
```

Devuelve:
```python
{
    "dnbr": np.ndarray,       # shape (T,), float32, estrictamente positivo (> 0)
    "pct": np.ndarray,        # shape (T,), float32, en grados Celsius
    "modo_dnbr": str,         # "log" o "acotado"
    "aviso": str,             # Aviso consultivo y no reemplazo del simulador
}
```
