"""Mapeo determinista de diagnóstico a procedimiento y alertas térmicas posteriores al disparo."""

from typing import Dict, Optional, Sequence

import numpy as np

from mapeo_eop.config import DNBR_LIMITE, FAMILIAS, PCT_LIMITE, TABLA_EOP


def procedimiento(familia: str, atws: bool) -> Dict[str, object]:
    """Procedimiento EOP recomendado para la familia de la Etapa 1 y la decisión de ATWS.

    `atws` es True solo si la regla de 006 recomendó «posible ATWS». La familia INCIERTO
    (la Etapa 1 se abstiene) no recomienda procedimiento y pide revisión humana.
    """
    if familia not in FAMILIAS:
        raise ValueError(f"Familia desconocida: {familia!r}. Valores válidos: {FAMILIAS}.")
    clave = (familia, bool(atws)) if familia == "TRANS" else (familia, False)
    return {
        "familia": familia,
        "procedimientos": list(TABLA_EOP[clave]),
        "revision_humana": familia == "INCIERTO",
    }


def alertas_termicas(dnbr: Sequence[float], pct: Sequence[float], t: Sequence[float],
                     t_disparo: Optional[float]) -> Dict[str, object]:
    """Alertas de DNBR y PCT solo en los instantes t ≥ t_disparo.

    Sin demanda de disparo (`t_disparo` None) no hay alertas: la operación normal no
    debe disparar avisos térmicos.
    """
    dnbr = np.asarray(dnbr, dtype=np.float64)
    pct = np.asarray(pct, dtype=np.float64)
    t = np.asarray(t, dtype=np.float64)
    alertas = []
    if t_disparo is not None:
        ventana = t >= t_disparo
        for i in np.flatnonzero(ventana & (dnbr < DNBR_LIMITE)):
            alertas.append({"tipo": "DNBR", "t_s": float(t[i]), "valor": float(dnbr[i])})
        for i in np.flatnonzero(ventana & (pct > PCT_LIMITE)):
            alertas.append({"tipo": "PCT", "t_s": float(t[i]), "valor": float(pct[i])})
    alertas.sort(key=lambda a: a["t_s"])
    return {
        "alertas": alertas,
        "n_alertas": len(alertas),
        "primera_alerta_s": alertas[0]["t_s"] if alertas else None,
    }
