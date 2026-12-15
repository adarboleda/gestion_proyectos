# Quickstart: Consola del operador bilingüe (`017-consola-operador-bilingue`)

## Generar la consola sobre PWR 3L real

Asegúrese de tener entrenados los modelos en `modelos\`:

```powershell
.venv\Scripts\construir-consola.exe --origen "C:\Users\Administrador\Desktop\Nuecleare\IA-Nuclear\PWR 3L" --etapa1 modelos\etapa1 --etapa2 modelos\etapa2 --estimador modelos\estimador_termico --salida resultados_consola
```

Abrir en cualquier navegador (sin servidor):

```powershell
start resultados_consola\consola_operador.html
```

## Ejecutar pruebas del módulo

```powershell
.venv\Scripts\python.exe -m pytest tests/consola_operador -v
```
