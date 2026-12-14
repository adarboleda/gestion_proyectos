# Research: Entrenar la FNN-SELU con penalización física (`012-fnn-selu-fisica`)

## 1. Distribución real observada de DNBR y PCT (`TPCT`) en PWR 3L

Inspeccionando las 91 corridas usables reales de `C:\Users\Administrador\Desktop\Nuecleare\IA-Nuclear\PWR 3L` (`300` pasos a `1 s`, `33` columnas totales = `26` de entrada + `7` de margen):
- **`DNBR`**: mínimo `1.6474`, percentil 1 `1.7497`, percentil 5 `2.2862`, mediana `5.5376`, percentil 95 `525.1752`, máximo `11503.4541`.
- **`TPCT` (PCT en °C)**: mínimo `145.03`, percentil 5 `158.54`, mediana `330.59`, percentil 95 `550.45`, máximo `606.11`.

### Hallazgo clave de escala en DNBR
Tras el disparo del reactor (*scram*), el flujo de calor cae drásticamente y `DNBR` crece hasta `> 11000`. Un ajuste directo mediante `StandardScaler` y `MSE` en espacio lineal penaliza casi exclusivamente los errores grandes en la cola post-scram (`DNBR > 500`), haciendo invisible un error de `1.0` a plena potencia (`DNBR ≈ 2.29`), que es precisamente la región crítica de seguridad térmica, y permitiendo predicciones lineales negativas tras el desplazamiento de media/desviación.

## 2. Solución dual: `log(DNBR)` vs `DNBR` acotado

1. **Modo `log` (por defecto)**:
   - Transformación directa: $z = \ln(\max(\text{DNBR}, 10^{-6}))$.
   - Transformación inversa: $\widehat{\text{DNBR}} = \exp(\min(\max(\hat{z}, -20.0), 12.0))$.
   - Propiedades:
     - Convierte un error absoluto pequeño en plena potencia ($\text{DNBR} \approx 2.29$) en un error relativo equivalente al de zonas post-scram ($\Delta \ln \text{DNBR} \approx \Delta \text{DNBR} / \text{DNBR}$), equilibrando automáticamente el peso en el MSE.
     - Garantiza $\widehat{\text{DNBR}} > 0$ estrictamente por definición matemática de la función exponencial.
2. **Modo `acotado` (opcional, `--modo-dnbr acotado`)**:
   - Acota el objetivo bruto al rango `[1.0, 5.0]` siguiendo `thermal_pwr3l.py` de `IA-Nuclear` (donde valores $\ge 5.0$ corresponden a márgenes amplios post-scram fuera de riesgo de crisis de ebullición).
   - Durante el entrenamiento la penalización PINN se aplica sobre el valor físico desnormalizado previo al recorte para proporcionar gradiente corrector si la red intenta salir por debajo de `1.0` o ser negativa; al invertir para inferencia y evaluación, se acota a `[1.0, 5.0]`, garantizando `0` valores negativos.

## 3. Arquitectura FNN-SELU y parámetros en PWR 3L

- Basada en `model_fase3.py` (Qi Lu et al., 2021) y ajustada empíricamente para PWR 3L en `thermal_pwr3l.py`:
  - 7 capas lineales (`[256, 256, 128, 128, 64, 64]` ocultas + salida lineal de 2 salidas).
  - Activación `nn.SELU()` + inicialización LeCun normal ($\mathcal{N}(0, \sqrt{1/\text{fan\_in}})$, bias 0).
  - `dropout = 0.0` y `lr = 3e-4` por defecto: como documenta `thermal_pwr3l.py`, `AlphaDropout(0.1)` con `lr = 1e-3` inducía sesgos de ~30 °C en estado nominal en PWR 3L, mientras `dropout = 0.0` y `lr = 3e-4` eliminan ese sesgo manteniendo convergencia suave con `SELU`. El parámetro `dropout` sigue siendo configurable para pruebas o experimentos.

## 4. Penalización física (PINN loss)

- Ecuación de pérdida durante el entrenamiento:
  $$\mathcal{L}_{\text{total}} = \text{MSE}(\hat{y}_{\text{norm}}, y_{\text{norm}}) + \lambda_{\text{pinn}} \cdot \mathcal{L}_{\text{pinn}}$$
  $$\mathcal{L}_{\text{pinn}} = \text{mean}(\text{ReLU}(1.0 - \widehat{\text{DNBR}}_{\text{fís}})) + 0.01 \cdot \text{mean}(\text{ReLU}(100.0 - \widehat{\text{PCT}}_{\text{fís}}))$$
- En modo `log`, $\widehat{\text{DNBR}}_{\text{fís}} = \exp(\text{clamp}(\hat{z}_{\text{DNBR}}, \max=12.0))$; la penalización empuja cualquier predicción bajo el piso físico conservador de `1.0` sin sufrir explosiones numéricas de `exp()`.
- En modo `acotado`, $\widehat{\text{DNBR}}_{\text{fís}} = \hat{y}_{\text{DNBR, desnorm}}$ (sin recorte dentro del grafo diferenciable) para conservar gradiente cuando $\hat{y} < 1.0$.
- El coeficiente `0.01` escala el piso de temperatura (`°C`, rango ~150–600) al orden de magnitud de `DNBR`.
- El `early stopping` monitorea exclusivamente `val_mse` puro.
