# Contrato de Línea de Órdenes: `entrenar-estimador-termico`

## 1. Uso

```bash
entrenar-estimador-termico [--origen CARPETA] [--salida CARPETA] [--modo-dnbr {log,acotado}] [--semilla NUM] [--epocas NUM] [--lambda-pinn FLOAT]
```

| Argumento | Tipo | Por defecto | Descripción |
|---|---|---|---|
| `--origen` | `str` | `../IA-Nuclear/PWR 3L` | Carpeta del dataset PWR 3L (solo lectura). |
| `--salida` | `str` | `modelos/estimador_termico` | Carpeta donde se publican atómicamente los 4 artefactos. |
| `--modo-dnbr` | `str` | `log` | Representación de DNBR: `log` (`log(DNBR)`) o `acotado` (`[1.0, 5.0]`). |
| `--semilla` | `int` | `42` | Semilla reproducible para reparto, barajado e inicialización. |
| `--epocas` | `int` | `40` | Número máximo de épocas de entrenamiento. |
| `--lambda-pinn` | `float` | `0.1` | Peso de la penalización física (PINN loss) en el entrenamiento. |

---

## 2. Códigos de Salida

| Código | Significado |
|---|---|
| `0` | Éxito: modelo entrenado, evaluado y 4 artefactos publicados atómicamente. |
| `1` | Error en los datos de entrada, argumentos inválidos o error de escritura en disco. |
| `3` | Falta dependencia requerida (`torch` no instalado). |
