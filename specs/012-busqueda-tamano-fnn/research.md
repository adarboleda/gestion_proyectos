# Research: Búsqueda del tamaño de la red FNN-SELU (012)

## R1. Entradas y objetivos

- **Decision**: 130 entradas por segundo: las 26 variables medibles (`VARIABLES_ENTRADA` de 002) menos su valor en t = 0, más la media, el máximo, el mínimo y la desviación acumulados de esas diferencias en [0, t]. Objetivos: DNBR acotado a [1, 5] y PCT (`TPCT`) en °C.
- **Rationale**: Es el estimador térmico de referencia de IANuclear para PWR 3L (`thermal_pwr3l.py`), que alcanzó R² 0,983/0,992. Los acumulados son causales. El DNBR por encima de 5 no tiene interés de seguridad y llega a miles tras el disparo (máx. 11 503 en ATWS); sin acotarlo dominaría la pérdida.
- **Alternatives considered**: Ventana deslizante de 30 s como en 005: pierde la memoria del estado inicial y añade un hiperparámetro ajeno a la tarea. Ruido de medición en las entradas (lo usaba la referencia): se omite para que la comparación entre tamaños sea determinista; queda para la red de margen del sistema.

## R2. Procedimiento de entrenamiento

- **Decision**: Adam con tasa 3·10⁻⁴, lotes de 256 filas barajadas con un generador sembrado, 20 épocas, pérdida MSE sobre los objetivos estandarizados, sin abandono. Entradas estandarizadas con la media y la desviación del entrenamiento (desviación mínima 10⁻²) y recortadas a [−10, 10]. Igual para las 13 configuraciones.
- **Rationale**: La referencia documenta que con AlphaDropout 0,1 y tasa 10⁻³ la red no ajustaba; con estos valores sí. Mismo procedimiento para todas: la única diferencia entre configuraciones es el tamaño.
- **Alternatives considered**: Parada temprana con una validación interna: cambiaría las épocas por configuración y exige otro corte de los datos dentro de cada partición. Ajustar la tasa por tamaño: multiplicaría la búsqueda y mezcla dos efectos.

## R3. Arquitectura e inicialización

- **Decision**: `profundidad` capas ocultas Linear(ancho) + SELU, salida Linear(2). Pesos con normal de media 0 y desviación √(1/fan_in) (LeCun normal) y sesgos en cero. Referencia: 6 capas ocultas de 10 neuronas (aclaración del 2026-12-05).
- **Rationale**: SELU se autonormaliza solo con la inicialización LeCun; es la de `FNNSELUSurrogate` de la referencia y la de Qi Lu et al.
- **Alternatives considered**: Inicialización por defecto de PyTorch (Kaiming uniforme): rompe la autonormalización.

## R4. Particiones de validación cruzada

- **Decision**: Función propia `formar_particiones(grupos, k=5, semilla)` sobre los grupos de `formar_grupos` del reparto (los de entrenamiento y validación). Por familia (NORM, LOCA, ATWS), los grupos se ordenan de mayor a menor tamaño (empates por un sorteo con la semilla) y cada uno va a la partición con menos corridas de esa familia (empates, la de menos corridas en total y luego la de menor índice).
- **Rationale**: Garantiza que cada partición evalúe las tres familias, de modo que el error en plena potencia de cada partición sea comparable. Hay 16 grupos NORM, 11 LOCA (uno de 8 corridas) y 18 ATWS en entrenamiento y validación: alcanza para k = 5.
- **Alternatives considered**: `particionar_kfold_por_grupos` de 011: equilibra solo el total de corridas y puede dejar una partición sin ATWS o sin LOCA; además identifica el grupo por atributos de la corrida en lugar de usar los grupos de 004.

## R5. Región de plena potencia y error combinado

- **Decision**: Región = segundos con `PWNT ≥ 0,98 · PWNT(0)`. Error combinado de una partición en una región = (MAE_DNBR / σ_DNBR + MAE_PCT / σ_PCT) / 2, con σ la desviación del objetivo en esa misma región de las corridas de entrenamiento de la partición. Error estándar = desviación muestral entre particiones / √k.
- **Rationale**: Aclaraciones del 2026-12-05. PWNT es medible en tiempo real; en la región el DNBR va de 1,74 a 2,41, cerca de su límite. Normalizar por la dispersión de la región da el mismo peso a DNBR (adimensional, ~0,1 de dispersión) y PCT (°C).
- **Alternatives considered**: Normalizar por la dispersión global: el DNBR global (hasta 5) haría el error del DNBR en la región casi irrelevante.

## R6. Regla de elección y comparación con la referencia

- **Decision**: Solo configuraciones de la cuadrícula sin fallos. Mejor = menor media del error combinado en plena potencia; candidatas = las de media ≤ mejor + error estándar del mejor; entre ellas, menor media del error combinado global; luego menos parámetros. Comparación con la referencia: diferencia pareada por partición (referencia − configuración) en plena potencia y en global, con su media y su error estándar; «mejora significativa» si la media supera su error estándar.
- **Rationale**: La regla de un error estándar (Breiman et al.) evita elegir por diferencias dentro del ruido entre particiones; la pareada aprovecha que todas usan las mismas particiones.
- **Alternatives considered**: Mínimo estricto y promedio ponderado: descartados en la aclaración.

## R7. Determinismo

- **Decision**: Semilla por entrenamiento = semilla base + 1000·índice de partición + índice de configuración (finales: partición 99); `torch.manual_seed` y un `torch.Generator` sembrado para barajar; cálculo en float32 en CPU con el número de hilos por defecto. Se comprueba con dos ejecuciones reales (SC-004).
- **Rationale**: En CPU, con los mismos hilos, las operaciones de PyTorch usadas (lineales, SELU, Adam) son deterministas.
- **Alternatives considered**: `torch.use_deterministic_algorithms(True)`: innecesario en CPU para estas operaciones.

## R8. Salidas y publicación

- **Decision**: `busqueda.json` (todo), `particiones.csv`, `resumen.csv`, `prueba.csv` y `reporte.txt`, publicados con `preparacion_datos.salida.publicar` (todos o ninguno). Los CSV empiezan con una línea `# aviso: …`. El tiempo de entrenamiento se informa pero no entra en la comparación de reproducibilidad.
- **Rationale**: Mismo patrón que 008 y 011.
