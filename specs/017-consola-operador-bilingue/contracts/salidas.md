# Contrato de Salidas: `src/consola_operador/`

1. `consola_operador.html`: documento HTML5 autosuficiente en español e inglés (`lang="es"`, con selector dinámico `ES / EN`), que incluye:
   - Barra superior con marca, selector de idioma (`ES / EN`), selector de corrida y banner consultivo permanente.
   - Controles de reproducción paso a paso (`Reproducir/Pausar`, `−1 s`, `+1 s`, `Reiniciar`, velocidad `×1..×10`, deslizador temporal `t`).
   - Tarjetas sincronizadas en `t` para Diagnóstico (Etapa 1 + Etapa 2 + ATWS), Procedimiento EOP y Alertas térmicas.
   - Gráficos SVG interactivos para `DNBR(t)` y `PCT(t)` (estimador FNN-SELU vs simulador + umbrales indicativos + cursor en `t`).
   - Panel de Explicación Local (sensores influyentes y frases bilingües) y Panel de Explicación Contrafáctica (variables, deltas físicos y procedimiento alternativo en ES/EN).
2. `datos_consola.json`: estructura JSON exacta incrustada en la consola para validación y auditoría automatizada.
