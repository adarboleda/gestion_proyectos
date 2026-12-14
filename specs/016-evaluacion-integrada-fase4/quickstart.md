# Guía rápida: evaluación integrada de la Fase 4 (016)

## Requisitos

- Entorno del proyecto con el extra `modelo` (PyTorch) y, opcional, `explicabilidad` (SHAP): `uv pip install -e ".[modelo,explicabilidad]"`.
- Datos de PWR 3L: variable `IANUCLEAR_DATOS` apuntando a la carpeta que contiene `PWR 3L`.
- Tres modelos guardados en `modelos/` (no se versionan), entrenados con la misma semilla y los mismos datos:

```powershell
$env:IANUCLEAR_DATOS = "D:/Personal/IANuclear"
.venv\Scripts\entrenar-etapa1.exe --origen "$env:IANUCLEAR_DATOS/PWR 3L" --salida modelos\etapa1
.venv\Scripts\entrenar-etapa2.exe --origen "$env:IANUCLEAR_DATOS/PWR 3L" --salida modelos\etapa2
.venv\Scripts\entrenar-estimador-termico.exe --origen "$env:IANUCLEAR_DATOS/PWR 3L" --salida modelos\estimador_termico
```

## Ejecutar

```powershell
.venv\Scripts\evaluar-fase4.exe --origen "$env:IANUCLEAR_DATOS/PWR 3L"
```

Publica los ocho archivos de [contracts/salidas.md](contracts/salidas.md) en `resultados_evaluacion_fase4/` e imprime el reporte.

## Escenarios de validación

1. **Cobertura**: `linea_tiempo.csv` tiene una fila por corrida de prueba y segundo (3 900 con los datos actuales) y `explicaciones.csv` una explicación por instante explicado.
2. **ATWS causal**: en una corrida ATWS, `decision_atws` pasa de `sin demanda` a `en espera` y a `posible ATWS` sin saltarse la espera, y `procedimiento` no contiene `FR-S.1` antes de ese segundo.
3. **Sin fuga**: `pytest tests/evaluacion_fase4` comprueba que una corrida de prueba en entrenamiento o validación se rechaza sin publicar nada, y que la recomendación en `t` no cambia al alterar filas posteriores.
4. **Suma exacta**: en `resumen_familias.csv`, `correcto + abstencion + error_confianza_alta` y `proc_coincide + proc_ninguno + proc_distinto` valen `segundos` en todos los grupos.
5. **Coincidencia con 008**: las metas `diagnostico_10s` y `atws_3s` del reporte coinciden con `medir-tiempo-deteccion` sobre la misma partición de prueba.
6. **Reproducibilidad**: dos ejecuciones con la misma semilla dan archivos idénticos salvo `tiempos.csv`.
7. **Respaldo**: `evaluar-fase4 --sin-shap` publica lo mismo con todas las explicaciones por oclusión y lo declara.
8. **Falla segura**: sin `modelos/estimador_termico` termina con código 1, un mensaje que dice cómo obtenerlo y sin crear la carpeta de salida.

## Resultados con datos reales

(Se completan al terminar la implementación.)
