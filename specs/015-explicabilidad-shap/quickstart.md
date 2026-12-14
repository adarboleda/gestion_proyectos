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

Corrida del 14/12/2026 con los datos reales de PWR 3L, `modelos/etapa1` y `modelos/etapa2` (semilla 42, 13 corridas de prueba, `shap` 0.54.1, 33 diagnósticos explicados, 0 errores de SHAP). `modelos/etapa2` se entrenó para esta corrida con `entrenar-etapa2` (009) y no estaba guardado antes. Tiempo total: unos 23 s.

**Reproducibilidad.** Dos ejecuciones seguidas con la misma semilla dieron archivos idénticos byte a byte, salvo `tiempos.csv`.

**Los diagnósticos que se explican no siempre son firmes.** Se explica lo que el modelo emite, sea o no firme:

| Etapa | Familia real | Diagnósticos | Firmes | Resultado |
|---|---|---|---|---|
| 1 | LOCA (LOCA y LOCAC) | 10 | 2 | 8 `INCIERTO` (ninguna clase llega a 0,80 en +10 s o +30 s); se explican las dos clases más probables |
| 1 | NORM | 3 | 3 | `NORM` |
| 1 | TRANS | 10 | 10 | `TRANS` |
| 2 | LOCA y LOCAC | 10 | 0 | todos `UNCERTAIN` (el modelo de 009 no decide en esta partición) |

**Sensores que justifican cada familia (Etapa 1, SHAP).** LOCA: `WCHG` (caudal de carga) entre los 3 primeros en 7 de 10 diagnósticos, con aporte medio de +0,299 a la probabilidad. TRANS: `WSTA` (8/10), `NSGA` (7/10) y `WRCA` (6/10). NORM: `WCHG` (3/3), pero con aporte medio de solo +0,032. En 4 diagnósticos ningún sensor alcanza el aporte mínimo de 0,01 y la salida dice «Ningún sensor se destaca».

**Fidelidad frente al azar.** Al ocluir los 3 sensores señalados la probabilidad cae más que al ocluir 3 sensores al azar en todos los grupos de Etapa 1 (LOCA 0,518 frente a 0,049; TRANS 0,284 frente a 0,007 con SHAP; NORM 0,044 frente a 0,007). Una excepción: en TRANS con SHAP el sensor señalado supera al azar en el 90 % de los casos, no en el 100 %.

**Acuerdo entre SHAP y oclusión (Etapa 1).** Coinciden en promedio 2,30 de 3 sensores en LOCA, 1,67 en NORM y 1,60 en TRANS; la correlación de Spearman media es 0,74, 0,63 y 0,45. El acuerdo es moderado, sobre todo en TRANS. Una posible causa son los pares redundantes de los lazos A y B (por ejemplo `WFWA`/`WFWB`), que pueden repartirse el aporte de forma distinta según el método; no se verificó.

**Etapa 2: la explicación es débil.** Los aportes son de +0,001 a +0,005 en probabilidad y la fidelidad es 0,005 (LOCA) y 0,003 (LOCAC) frente a 0,0003 y 0,0014 al azar: supera al azar, pero en cifras absolutas casi nulas, porque el modelo de 009 apenas discrimina las ramas. Con solo 2 jugadores (PWR y PWNT) SHAP es exacto y su primer sensor siempre coincide con el de oclusión (coincidencia 1,00 y correlación 1,00), así que ese acuerdo no aporta información. No debe leerse como una explicación fiable de la rama.

**Tiempos (dependen de la máquina).** Etapa 1: oclusión 0,006 s y SHAP 0,13 s de mediana (percentil 95 de 0,012 s y 0,25 s). Etapa 2: oclusión 0,012 s y SHAP 0,022 s.

**Defecto encontrado y corregido con los datos reales.** La suma de aportes de SHAP se apartó hasta 4,7e-6 de la probabilidad por la precisión simple (float32) del modelo; se relajó la tolerancia de aditividad de 1e-6 a 1e-4. También apareció «a -0,00 t/h» en una frase y se corrigió.
