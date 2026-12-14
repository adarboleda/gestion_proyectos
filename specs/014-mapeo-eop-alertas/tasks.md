# Tareas: Mapeo EOP determinista y alertas térmicas (KAN-32)

- [x] T001 Crear rama `014-mapeo-eop-alertas` desde `origin/main` (worktree `gestion_proyectos-014`)
- [x] T002 Escribir `spec.md` con historias, requisitos y criterios
- [x] T003 Escribir pruebas de tabla y de ventana de alertas (`tests/mapeo_eop/`) antes de implementar
- [x] T004 Implementar `config.py` (tabla y umbrales) y `mapeo.py`
- [x] T005 Implementar `cli.py` y `__main__.py`, leyendo corridas de prueba de la regla desde el origen
- [x] T006 Correr el comando sobre el conjunto de prueba y guardar `resultados_mapeo_eop/`
- [x] T007 Suite completa en la rama (540 pasan, 1 saltada; 1 prueba corregida)
- [ ] T008 Validar umbrales y tabla con la experta (KAN-37 pide lo mismo)
- [ ] T009 Revisar falsas alarmas de Etapa 1 en corridas NORM (R33, R36, R40)
- [ ] T010 Registrar sesiones de `speckit-metricas` para 014
- [ ] T011 Commit y PR hacia `main` (lo hace Marcelo)
