"""Acceso a la colección Sentinel-2 en Earth Engine."""

from datetime import date, timedelta

import ee

# Nivel 2A (reflectancia de superficie: ya corregida por la atmósfera) y "harmonized":
# Google corrige el desplazamiento de +1000 que ESA agregó a los valores desde enero de 2022,
# así las imágenes viejas y nuevas son comparables en el análisis temporal.
COLECCION_S2 = "COPERNICUS/S2_SR_HARMONIZED"

# Propiedades de cada imagen que se listan, con el nombre que usamos en Python.
PROPIEDADES_LISTADO = {
    "id": "system:index",
    "fecha_ms": "system:time_start",
    "nubes_pct": "CLOUDY_PIXEL_PERCENTAGE",
    "tile": "MGRS_TILE",
    "satelite": "SPACECRAFT_NAME",
}


def fin_exclusivo(hasta_inclusive: date) -> date:
    """filterDate de Earth Engine excluye la fecha final: para incluir 'hasta' se pide hasta el día siguiente."""
    return hasta_inclusive + timedelta(days=1)


def imagenes_del_lote(lote: ee.Geometry, desde: date, hasta_exclusiva: date) -> ee.ImageCollection:
    """Imágenes Sentinel-2 que tocan el lote entre dos fechas UTC (la final excluida), ordenadas por fecha.

    No descarga nada: devuelve una consulta que Earth Engine ejecuta recién cuando se pide un resultado.
    """
    return (
        ee.ImageCollection(COLECCION_S2)
        .filterBounds(lote)
        .filterDate(desde.isoformat(), hasta_exclusiva.isoformat())
        .sort("system:time_start")
    )


def listar_imagenes(lote: ee.Geometry, desde: date, hasta: date) -> dict[str, list]:
    """Propiedades de las imágenes del lote entre desde y hasta (ambas inclusive, UTC).

    Devuelve un diccionario de listas paralelas (una por propiedad), pedido con un único getInfo():
    aggregate_array junta una propiedad de todas las imágenes del lado del servidor.
    """
    coleccion = imagenes_del_lote(lote, desde, fin_exclusivo(hasta))
    return ee.Dictionary({
        nombre: coleccion.aggregate_array(propiedad) for nombre, propiedad in PROPIEDADES_LISTADO.items()
    }).getInfo()
