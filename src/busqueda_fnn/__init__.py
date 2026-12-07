"""Búsqueda del tamaño de la red FNN-SELU con validación cruzada en PWR 3L (funcionalidad 012).

Compara 12 tamaños (anchos {32, 64, 128, 256} × profundidades {3, 5, 6}) y la red de 10 neuronas de
Qi Lu et al. como referencia, estimando DNBR y PCT en cada segundo; elige por el error en la región de
plena potencia. Resultado consultivo.
"""
