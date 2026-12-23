"""Estadísticas del NDVI de un lote (HU-05). Funciones puras: no usan Earth Engine."""

from dataclasses import dataclass

import numpy as np

PERCENTILES = (10, 50, 90)

# Mínimo de superficie del lote sin nubes ni sombras para analizar una imagen (HU-09, D21).
# Con menos, las estadísticas describen solo una parte del lote y las zonas tapadas no se pueden comparar.
MINIMO_VALIDO_PCT = 80.0


@dataclass(frozen=True)
class EstadisticasNdvi:
    """Resumen del NDVI de un lote. Si no hay píxeles válidos, los valores son None."""

    pixeles_total: int  # píxeles del interior del lote, tengan dato o no
    pixeles_validos: int  # los que tienen NDVI (no enmascarados)
    media: float | None
    desvio: float | None
    p10: float | None
    p50: float | None
    p90: float | None

    @property
    def porcentaje_valido(self) -> float:
        return 100 * self.pixeles_validos / self.pixeles_total if self.pixeles_total else 0.0


def calcular_estadisticas(valores: np.ndarray, dentro: np.ndarray) -> EstadisticasNdvi:
    """Calcula el resumen sobre los píxeles válidos (dentro del lote y con dato).

    - Se calcula en float64 por precisión. Con NumPy la diferencia frente a float32 es mínima
      (del orden de 1e-8 en un millón de píxeles), pero el costo también: es una buena práctica barata.
    - Desvío poblacional (ddof=0): los píxeles son TODO el lote, no una muestra de él.
    - Percentiles con interpolación lineal (el método por defecto de NumPy).
    """
    dentro = dentro.astype(bool)
    validos = valores[dentro & ~np.isnan(valores)].astype(np.float64)
    total = int(dentro.sum())
    if validos.size == 0:
        return EstadisticasNdvi(total, 0, None, None, None, None, None)
    p10, p50, p90 = (float(p) for p in np.percentile(validos, PERCENTILES))
    return EstadisticasNdvi(
        pixeles_total=total,
        pixeles_validos=int(validos.size),
        media=float(validos.mean()),
        desvio=float(validos.std(ddof=0)),
        p10=p10,
        p50=p50,
        p90=p90,
    )
