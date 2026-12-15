# Quickstart: Explicaciones contrafácticas (`016-explicaciones-contrafacticas`)

## Ejecutar sobre PWR 3L real

Asegúrese de tener entrenada la Etapa 1 en `modelos\etapa1`:

```powershell
.venv\Scripts\entrenar-etapa1.exe --origen "C:\Users\Administrador\Desktop\Nuecleare\IA-Nuclear\PWR 3L" --salida modelos\etapa1
.venv\Scripts\explicar-contrafacticos.exe --origen "C:\Users\Administrador\Desktop\Nuecleare\IA-Nuclear\PWR 3L" --etapa1 modelos\etapa1 --salida resultados_contrafacticos --max-variables 5
```

## Uso consultivo en Python

```python
from clasificador_etapa1.prediccion import cargar
from contrafacticos.motor import MotorContrafactico
from contrafacticos.perfiles import construir_perfiles

clasificador = cargar("modelos/etapa1")
perfiles = construir_perfiles(corridas, clasificador.configuracion)
motor = MotorContrafactico(clasificador, perfiles, max_variables=5)
resultado = motor.explicar(serie_26_vars, instante=30)
print(resultado["narrativa"])
```

## Ejecutar pruebas del módulo

```powershell
.venv\Scripts\python.exe -m pytest tests/contrafacticos -v
```
