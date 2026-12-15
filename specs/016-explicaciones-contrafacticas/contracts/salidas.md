# Contrato de Salidas: `src/contrafacticos/`

## 1. Artefactos Publicados en `--salida`

1. `contrafacticos.json`: reporte estructurado completo (`aviso`, `configuracion`, `perfiles_entrenamiento`, `resumen_prueba`, `resultados`).
2. `contrafacticos.txt`: reporte legible con resumen comparativo `k <= 2` vs `k <= max_variables`, distribución por `k` y narrativas contrafácticas por corrida e instante.
3. `contrafacticos.csv`: tabla resumen por instancia evaluada (corrida, instante, procedimiento original/contrafactual, `k`, variables, `alpha` y verificación).

---

## 2. API Programática (`contrafacticos.motor`)

```python
from contrafacticos.perfiles import construir_perfiles
from contrafacticos.motor import MotorContrafactico

perfiles = construir_perfiles(corridas, clasificador.configuracion)
motor = MotorContrafactico(clasificador, perfiles, max_variables=5, alpha_step=0.1)
resultado = motor.explicar(serie_cruda, instante=30, atws=False)
```
