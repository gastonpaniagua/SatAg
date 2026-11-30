"""Acceso a la colección Sentinel-2 en Earth Engine."""

from datetime import date

import ee

# Nivel 2A (reflectancia de superficie: ya corregida por la atmósfera) y "harmonized":
# Google corrige el desplazamiento de +1000 que ESA agregó a los valores desde enero de 2022,
# así las imágenes viejas y nuevas son comparables en el análisis temporal.
COLECCION_S2 = "COPERNICUS/S2_SR_HARMONIZED"


def imagenes_del_lote(lote: ee.Geometry, desde: date, hasta: date) -> ee.ImageCollection:
    """Imágenes Sentinel-2 que tocan el lote entre dos fechas (hasta es exclusiva), ordenadas por fecha.

    No descarga nada: devuelve una consulta que Earth Engine ejecuta recién cuando se pide un resultado.
    """
    return (
        ee.ImageCollection(COLECCION_S2)
        .filterBounds(lote)
        .filterDate(desde.isoformat(), hasta.isoformat())
        .sort("system:time_start")
    )
