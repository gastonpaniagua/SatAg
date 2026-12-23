"""Detección de píxeles con NDVI anómalo dentro de un lote (HU-10). Funciones puras: no usan Earth Engine.

"Anómalo" quiere decir distinto del resto del lote en esa imagen. No indica la causa.
"""

from dataclasses import dataclass

import numpy as np

# Diferencia de NDVI con la mediana del lote a partir de la cual un píxel es anómalo (D22).
UMBRAL_ANOMALIA = 0.10


@dataclass(frozen=True)
class AnomaliasNdvi:
    """Píxeles anómalos de un lote: dos matrices booleanas con la misma forma que el NDVI."""

    baja: np.ndarray  # NDVI por debajo de la mediana en más del umbral
    alta: np.ndarray  # NDVI por encima de la mediana en más del umbral
    mediana: float | None  # None si el lote no tiene píxeles válidos
    umbral: float


def detectar_anomalias(valores: np.ndarray, dentro: np.ndarray, umbral: float = UMBRAL_ANOMALIA) -> AnomaliasNdvi:
    """Marca los píxeles que se apartan de la mediana del lote en más del umbral.

    Los píxeles de fuera del lote o sin dato (NaN: nube o sombra) no cuentan para la mediana ni se marcan.
    """
    if umbral <= 0:
        raise ValueError(f"El umbral debe ser mayor que 0 (recibido: {umbral}).")
    validos = dentro.astype(bool) & ~np.isnan(valores)
    if not validos.any():
        vacia = np.zeros(valores.shape, dtype=bool)
        return AnomaliasNdvi(baja=vacia, alta=vacia.copy(), mediana=None, umbral=umbral)

    ndvi = valores.astype(np.float64)
    mediana = float(np.median(ndvi[validos]))
    diferencia = ndvi - mediana  # NaN donde no hay dato: toda comparación con NaN da False
    return AnomaliasNdvi(
        baja=validos & (diferencia < -umbral),
        alta=validos & (diferencia > umbral),
        mediana=mediana,
        umbral=umbral,
    )
