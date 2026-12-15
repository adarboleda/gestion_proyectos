# Contrato de Línea de Órdenes: `explicar-contrafacticos`

## 1. Uso

```bash
explicar-contrafacticos [--origen CARPETA] [--etapa1 CARPETA] [--regla CARPETA] [--salida CARPETA] [--max-variables NUM] [--alpha-step FLOAT] [--top-candidatas NUM] [--semilla NUM]
```

| Argumento | Tipo | Por defecto | Descripción |
|---|---|---|---|
| `--origen` | `str` | `../IA-Nuclear/PWR 3L` | Carpeta del dataset PWR 3L (solo lectura). |
| `--etapa1` | `str` | `modelos/etapa1` | Carpeta con `modelo.pt` y `modelo.json` de Etapa 1. |
| `--regla` | `str` | `resultados_regla_atws` | Carpeta opcional con `evaluacion.csv` de ATWS (006); si existe se cruza `atws_activo`. |
| `--salida` | `str` | `resultados_contrafacticos` | Carpeta donde se publican los 3 artefactos. |
| `--max-variables` | `int` | `5` | Número máximo de variables a combinar (`1..26`, soporta `k > 2`). |
| `--alpha-step` | `float` | `0.1` | Paso de interpolación hacia el perfil objetivo (`(0, 1]`). |
| `--top-candidatas` | `int` | `6` | Máximo de variables top-sensibilidad combinadas exhaustivamente para `k >= 2`. |
| `--semilla` | `int` | `42` | Semilla para reproducibilidad. |

---

## 2. Códigos de Salida

| Código | Significado |
|---|---|
| `0` | Éxito: evaluación contrafáctica completada y artefactos publicados atómicamente. |
| `1` | Error en argumentos, datos de origen, fuga en el modelo o fallo de escritura. |
| `3` | Falta dependencia requerida (`torch` no disponible). |
