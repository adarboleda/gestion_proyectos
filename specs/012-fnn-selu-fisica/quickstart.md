# Quickstart: Estimador Térmico FNN-SELU (`012-fnn-selu-fisica`)

## Entrenar y evaluar sobre PWR 3L

Modo por defecto (`log(DNBR)`):

```powershell
.venv\Scripts\entrenar-estimador-termico.exe --origen "C:\Users\Administrador\Desktop\Nuecleare\IA-Nuclear\PWR 3L" --salida modelos\estimador_termico
```

Modo alternativo con DNBR acotado `[1.0, 5.0]`:

```powershell
.venv\Scripts\entrenar-estimador-termico.exe --origen "C:\Users\Administrador\Desktop\Nuecleare\IA-Nuclear\PWR 3L" --salida modelos\estimador_termico_acotado --modo-dnbr acotado
```

## Uso consultivo en Python

```python
from estimador_termico.prediccion import cargar

estimador = cargar("modelos/estimador_termico")
salida = estimador.estimar(serie_26_vars)  # shape (T, 26)
print(salida["aviso"])
print("DNBR mínimo estimado:", float(salida["dnbr"].min()))
print("PCT máxima estimada (°C):", float(salida["pct"].max()))
```

## Ejecutar pruebas del módulo

```powershell
.venv\Scripts\python.exe -m pytest tests/estimador_termico -v
```
