# Contrato de Línea de Órdenes: `construir-consola`

## 1. Uso

```bash
construir-consola [--origen CARPETA] [--etapa1 CARPETA] [--etapa2 CARPETA] [--estimador CARPETA] [--regla CARPETA] [--salida CARPETA] [--con-shap] [--max-variables NUM] [--semilla NUM]
```

| Argumento | Tipo | Por defecto | Descripción |
|---|---|---|---|
| `--origen` | `str` | `../IA-Nuclear/PWR 3L` | Carpeta del dataset PWR 3L (solo lectura). |
| `--etapa1` | `str` | `modelos/etapa1` | Carpeta con modelo Etapa 1 guardado. |
| `--etapa2` | `str` | `modelos/etapa2` | Carpeta opcional con modelo Etapa 2 (si existe se integra). |
| `--estimador` | `str` | `modelos/estimador_termico` | Carpeta con modelo FNN-SELU guardado (012). |
| `--regla` | `str` | `resultados_regla_atws` | Carpeta opcional con `evaluacion.csv` de ATWS (006). |
| `--salida` | `str` | `resultados_consola` | Carpeta donde se publican los artefactos. |
| `--con-shap` | `flag` | `False` | Intenta SHAP antes del respaldo por oclusión (por defecto usa oclusión directa rápida). |
| `--max-variables` | `int` | `5` | Máximo de variables combinadas en explicaciones contrafácticas. |
| `--semilla` | `int` | `42` | Semilla reproducible. |

---

## 2. Códigos de Salida

| Código | Significado |
|---|---|
| `0` | Éxito: `consola_operador.html` y `datos_consola.json` publicados atómicamente. |
| `1` | Error en datos de entrada, modelos faltantes, fuga de datos o escritura en disco. |
| `3` | Falta PyTorch. |
