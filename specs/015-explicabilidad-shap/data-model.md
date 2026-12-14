# Modelo de datos: Explicabilidad local (015)

## Sensor (catálogo)

| Campo | Tipo | Regla |
|---|---|---|
| `variable` | texto | Una de las 26 variables medibles de PWR 3L (`P`, `TAVG`, …, `RM1`) o `PWR` (Etapa 2) |
| `nombre` | texto | Descripción en español para la frase («presión del primario») |
| `unidad` | texto o vacío | `bar`, `°C`, `t/h`, `%`, `m`, `PCTRAN`; vacío si no está documentada (la frase lo declara) |
| `ruido` | decimal ≥ 0 | σ documentado; para RM1 se calcula como 5 % de la referencia |
| `decimales` | entero | Redondeo mostrado en la frase |

## Referencia

| Campo | Tipo | Regla |
|---|---|---|
| `etapa` | `etapa1` o `etapa2` | |
| `valores` | vector (26 o 2) | Mediana por sensor (o por canal) en las corridas NORM de entrenamiento, en unidades físicas |
| `escalada` | vector (26 o 2) | `(valores − media) / escala` con el escalador guardado |
| `corridas` | lista de ids | Solo corridas NORM listadas como entrenamiento en el `modelo.json` |

## Explicación

| Campo | Tipo | Regla |
|---|---|---|
| `etapa` | `etapa1` o `etapa2` | |
| `instante_s` | entero | τ de la ventana; la serie usa solo filas ≤ τ |
| `ventana_s` | entero | `min(30, τ + 1)` |
| `diagnostico` | texto | Familia o rama recomendada, o `INCIERTO` / `UNCERTAIN`; `NO_APLICA` en Etapa 2 sin LOCA |
| `probabilidades` | dict clase → decimal | Salida del clasificador guardado |
| `clase_explicada` | texto | La recomendada; si es INCIERTO, cada una de las dos más probables |
| `metodo` | `shap` u `oclusion` | |
| `motivo_metodo` | texto | Vacío si es el método pedido; «SHAP no disponible» o «SHAP falló: …» si es respaldo |
| `valor_base` | decimal | Probabilidad con todo en referencia |
| `probabilidad` | decimal | Probabilidad con la ventana real |
| `aportes` | dict sensor → decimal firmado | En SHAP, `Σ aportes = probabilidad − valor_base` (error ≤ 1e-4, por la precisión simple del modelo) |
| `principales` | lista | Etapa 1: hasta 3 sensores con aporte positivo ≥ 0,01 a favor de la clase, con aporte y frase (lista vacía y «ningún sensor se destaca» si ninguno lo alcanza). Etapa 2: los 2 canales, con aporte y frase |
| `k` | entero | Sensores usados en fidelidad y acuerdo: 3 en Etapa 1, 1 en Etapa 2 |
| `frase_resumen` | texto | Unión de las frases con el aviso |
| `aviso` | texto | Aviso consultivo fijo |

## Evaluación (por corrida de prueba e instante)

| Campo | Tipo | Regla |
|---|---|---|
| `corrida`, `clase_real`, `instante_s` | | Corridas de prueba del `modelo.json` |
| `acuerdo_top` | entero 0–3 (Etapa 2: 0–1) | Coincidencia de los primeros sensores de SHAP y oclusión |
| `correlacion` | decimal | Spearman entre aportes SHAP y oclusión |
| `caida_top` | decimal | Caída de probabilidad al ocluir los k sensores señalados (por método) |
| `caida_azar` | decimal | Caída media al ocluir k sensores sorteados (20 sorteos, semilla) |
| `supera_azar` | booleano | `caida_top > caida_azar` |
| `segundos` | decimal | Tiempo de la explicación (solo en `tiempos.csv`) |

## Validaciones

- La serie debe ser `(T, 26)` en Etapa 1 y `(T, 2)` en Etapa 2, finita y con `T` ≥ 5 (Etapa 1) o ≥ 1 (Etapa 2), como en 005 y 009.
- Ninguna corrida explicada puede figurar en entrenamiento ni validación del `modelo.json`.
- Todos los ids de corrida listados en el `modelo.json` deben existir entre las corridas usables de los datos; si falta alguno, se rechaza con un mensaje que pide regenerar el modelo (el reparto cambió).
- Si la suma de aportes de SHAP se aparta más de 1e-4 de `probabilidad − valor_base`, la explicación se descarta por oclusión con el motivo «aditividad no cumplida».
