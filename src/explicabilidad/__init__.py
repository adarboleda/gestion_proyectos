"""Explicabilidad local con SHAP y respaldo por oclusión para PWR 3L (funcionalidad 015).

Para cada diagnóstico de la Etapa 1 (familia del evento) y de la Etapa 2 (rama caliente o fría) indica
qué sensores lo justifican, con una frase legible en unidades físicas. La atribución principal es SHAP;
si no está disponible o falla, se usa la oclusión de un sensor a la vez. Es una explicación consultiva:
describe la decisión del modelo, no la causa física del evento.
"""
