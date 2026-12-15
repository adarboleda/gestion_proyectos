# Research: Explicaciones contrafácticas (`016-explicaciones-contrafacticas`)

## 1. Referencia base en `IA-Nuclear` y brecha identificada

En `IA-Nuclear/NuclearPowerPlantAccidentData/pipeline/xai_counterfactual.py`, el algoritmo contrafáctico:
1. Toma la segunda clase más probable en softmax como único objetivo.
2. Calcula el perfil medio por paso de tiempo de la clase objetivo en `train`.
3. Prueba cada variable individual (`k = 1`) en pasos de `10 %` (`alpha = 0.1..1.0`).
4. Si ninguna lo logra, solo prueba las **2 variables top-SHAP** juntas (`max_features_joint = 2`).
5. Si tampoco cambia, se rinde con `no_flip_found`.

### Por qué es insuficiente en PWR 3L y para procedimientos EOP
- **26 sensores acoplados**: en sala de control PWR 3L existen pares redundantes (`THA`/`THB`, `TCA`/`TCB`, `WRCA`/`WRCB`, `PSGA`/`PSGB`, `WFWA`/`WFWB`, `WSTA`/`WSTB`) y variables termohidráulicas acopladas (`P`, `TAVG`, `LVPZ`, `LVCR`, `PWNT`, `WHPI`, `WECS`). Modificar una sola variable o solo 2 suele ser insuficiente para cruzar la frontera de decisión con confianza $\ge 0.80$, especialmente frente a un modelo Bi-LSTM que exige consistencia física conjunta.
- **Vínculo directo con procedimientos EOP (`mapeo_eop`)**: en la práctica operativa importa si cambia la **guía EOP recomendada** (`E-1/ES-1.2`, `E-0`, `FR-S.1`, `NORM` o `INCIERTO` / revisión humana), no solo una etiqueta interna sin contexto de acción.

## 2. Diseño de búsqueda de más de dos variables (`k = 1..max_variables`)

1. **Preselección por sensibilidad individual (`k = 1`)**:
   - Para cada familia objetivo candidata `F_obj` cuyo procedimiento difiera del original, evaluamos el desplazamiento `alpha = 1.0` de cada una de las `26` variables individuales sobre un solo batch `(26, 30, 26)` en PyTorch.
   - Esto entrega simultáneamente: (a) todas las candidatas con `k = 1` ordenadas por menor `alpha` al evaluar los 10 pasos en un único batch `(260, 30, 26)`, y (b) el ranking de sensibilidad `ΔP(F_obj)` por variable para esa muestra y objetivo concretos, sin depender obligatoriamente de correr SHAP aparte.
2. **Combinaciones de `k = 2, 3, 4, 5` (más de dos variables)**:
   - Se seleccionan las `top_m = 6` variables más influyentes hacia `F_obj` (por defecto `6`, ampliado si el usuario pide `max_variables > 6`).
   - Se generan todas las combinaciones `itertools.combinations(top_indices, k)` para cada `k` en `2..min(max_variables, len(top_indices))` (ej. `C(6,2)=15`, `C(6,3)=20`, `C(6,4)=15`, `C(6,5)=6`, total **56 combinaciones** evaluadas en lotes de `(n_combos * 10, 30, 26)` en milisegundos).
   - Si el usuario configura `max_variables > top_m` (hasta `26`), para `k > top_m` se añade además el prefijo determinista de las `k` variables más sensibles (`C(..., k)` completo sería combinatoriamente explosivo para `k=10` de 26, mientras el prefijo ordenado + combinaciones en `top_m` se mantiene manejable y exacto).
3. **Prioridad de cambio**:
   - Pasada 1 (óptima): cambio a un **procedimiento firme distinto** (`recomendacion != INCIERTO` y `procedimiento_nuevo != procedimiento_original`), buscando el menor `k` y dentro de `k` el menor `alpha`.
   - Pasada 2 (respaldo honesto): si ninguna combinación hasta `max_variables` logra un procedimiento firme distinto, se reporta la mínima combinación que lleva al recomendador a **abstención** (`INCIERTO` / revisión humana, `tipo_cambio = "abstencion"`).
   - Si ni siquiera eso cambia la recomendación, se reporta `encontrado = False`.

## 3. Regla de ATWS y Principio I (Consultivo)

En `mapeo_eop` (`014`), cuando `familia == "TRANS"` y `atws == True` (regla determinista de `006`), el procedimiento es `FR-S.1`, mientras que con `atws == False` es `E-0`. La regla ATWS es física y determinista sobre el disparo y flujo neutrónico; por tanto, un contrafactual neural de Etapa 1 explica qué tendría que cambiar en los sensores para que la Bi-LSTM cambie de familia y recomendación EOP asociada, declarando explícitamente cuando `atws=True` que la regla determinista de ATWS se evalúa en paralelo.
