# Plan de implementación: Mapeo EOP determinista y alertas térmicas (KAN-32)

**Rama**: `014-mapeo-eop-alertas` · **Spec**: [spec.md](spec.md)

## Decisiones técnicas
- **Tabla fija** en `src/mapeo_eop/config.py` (`TABLA_EOP`); no aprendida. Los umbrales térmicos también están ahí.
- **Entradas**: familia de la Etapa 1 (`clasificador_etapa1`, instante a instante desde TAU_MIN_S); decisión de ATWS de `resultados_regla_atws/evaluacion.csv` (006); DNBR y PCT del `estimador_termico` (012).
- **Conjunto de prueba**: las 13 corridas de prueba de la regla de ATWS, leídas del origen PWR 3L con `preparacion_pwr3l.lectura.cargar_corridas` (misma construcción que `X_test`: `serie[:, :N_ENTRADAS]`). No se usa `X_test` porque sus 14 corridas no coinciden con las de la regla; solo R29 aparece en ambos.
- **Solo lectura** del origen; salida en `resultados_mapeo_eop/` (ignorada por git).

## Módulos
- `mapeo_eop/config.py`: tabla y umbrales (propuestas).
- `mapeo_eop/mapeo.py`: `procedimiento(familia, atws)` y `alertas_termicas(dnbr, pct, t, t_disparo)`.
- `mapeo_eop/cli.py` y `__main__.py`: comando `python -m mapeo_eop` / `mapeo-eop`.

## Pruebas
- `tests/mapeo_eop/test_mapeo_eop_mapeo.py`: tabla completa y ventana de alertas (antes, después y sin disparo).
- `tests/mapeo_eop/test_mapeo_eop_cli.py`: error de entrada con código 1.

## Riesgos y límites conocidos
- Los umbrales (DNBR < 1.30, PCT > 1204 °C) y la tabla no están validados con la experta.
- En las corridas medidas el estimador nunca baja de DNBR 1.72 ni sube de PCT 555 °C: con estos umbrales no hay alertas en el conjunto de prueba.
- La Etapa 1 recomienda un procedimiento también en corridas NORM (R33 a los 45 s, R36 y R40 a los 29 s): falsas alarmas que vienen del clasificador, no de esta tabla.
