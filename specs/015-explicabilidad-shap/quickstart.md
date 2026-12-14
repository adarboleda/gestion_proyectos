# Guía rápida: explicabilidad local con SHAP (015)

> Recomendación consultiva: las explicaciones dicen qué sensores empujan la decisión del modelo; el operador valida y decide. No son la causa física del evento.

## Requisitos

```powershell
uv pip install -e ".[modelo,explicabilidad]" --python .venv\Scripts\python.exe
$env:IANUCLEAR_DATOS = "D:/Personal/IANuclear"
```

Los modelos guardados de 005 y 009 deben existir; si no, se regeneran (no se reentrenan al explicar):

```powershell
.venv\Scripts\entrenar-etapa1.exe --origen "$env:IANUCLEAR_DATOS/PWR 3L" --salida modelos/etapa1
.venv\Scripts\entrenar-etapa2.exe --origen "$env:IANUCLEAR_DATOS/PWR 3L" --salida modelos/etapa2
```

## Ejecutar

```powershell
.venv\Scripts\explicar-diagnostico.exe --origen "$env:IANUCLEAR_DATOS/PWR 3L"
```

Publica las salidas de [contracts/salidas.md](contracts/salidas.md) en `resultados_explicabilidad/`.

## Escenarios de validación

1. **Frase en unidades físicas**: abrir `explicaciones.csv` y comprobar que cada fila de LOCA cita sensores con unidades (bar, °C, t/h, %, m) y valores iniciales y finales.
2. **Aditividad**: `pytest tests/explicabilidad/unit/test_explicabilidad_atribucion.py` comprueba que la suma de aportes de SHAP iguala la probabilidad menos el valor base.
3. **Respaldo**: `explicar-diagnostico --sin-shap` publica las mismas tablas por oclusión y el reporte lo declara; sin la biblioteca el comportamiento es el mismo.
4. **Reproducibilidad**: ejecutar dos veces con la misma semilla; todas las salidas son idénticas salvo `tiempos.csv`.
5. **Sin fuga**: `pytest tests/explicabilidad` comprueba que la referencia usa solo corridas NORM de entrenamiento y que la explicación en `t` no cambia al alterar filas posteriores.

## Resultados con datos reales

(Se completan al terminar la implementación.)
