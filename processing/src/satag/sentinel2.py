"""Acceso a la colección Sentinel-2 en Earth Engine."""

from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone

import ee

# Nivel 2A (reflectancia de superficie: ya corregida por la atmósfera) y "harmonized":
# Google corrige el desplazamiento de +1000 que ESA agregó a los valores desde enero de 2022,
# así las imágenes viejas y nuevas son comparables en el análisis temporal.
# Verificado el 2026-11-30: en el lote, COPERNICUS/S2_SR menos esta colección da exactamente 1000
# en todos los píxeles, o sea que el desplazamiento ya está restado (no hay que restarlo de nuevo).
COLECCION_S2 = "COPERNICUS/S2_SR_HARMONIZED"

# Bandas para el NDVI (catálogo de Earth Engine): B4 = rojo (665 nm) y B8 = infrarrojo cercano (833-835 nm),
# las dos de 10 m. B8A también es NIR, pero de 20 m: se descarta para no perder resolución.
BANDA_ROJO = "B4"
BANDA_NIR = "B8"
# Los valores son reflectancia x 10.000 (UINT16): 1320 = 13,2 % de la luz reflejada.
ESCALA_REFLECTANCIA = 0.0001

# Propiedades de cada imagen que se listan, con el nombre que usamos en Python.
PROPIEDADES_LISTADO = {
    "id": "system:index",
    "fecha_ms": "system:time_start",
    "nubes_pct": "CLOUDY_PIXEL_PERCENTAGE",
    "tile": "MGRS_TILE",
    "satelite": "SPACECRAFT_NAME",
}


class SinImagenError(LookupError):
    """No hay imagen Sentinel-2 del lote en la fecha pedida."""


@dataclass(frozen=True)
class Grilla:
    """Grilla de píxeles de una banda: proyección y transformación afín.

    transform = [escala_x, 0, x_origen, 0, -escala_y, y_origen], en metros para una proyección UTM.
    Es como una regla que dice dónde cae cada píxel en el terreno.
    """

    crs: str
    transform: tuple[float, ...]

    @property
    def resolucion_m(self) -> float:
        return self.transform[0]


def imagen_por_id(id_imagen: str) -> ee.Image:
    """Imagen de la colección a partir de su system:index (el ID que informa la búsqueda)."""
    return ee.Image(f"{COLECCION_S2}/{id_imagen}")


def grilla_de_banda(imagen: ee.Image, banda: str) -> Grilla:
    """Lee de Earth Engine la proyección nativa y la transformación de una banda."""
    info = imagen.select(banda).getInfo()["bands"][0]
    return Grilla(crs=info["crs"], transform=tuple(info["crs_transform"]))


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


def fechas_con_imagen(lote: ee.Geometry, desde: date, hasta: date) -> list[date]:
    """Fechas UTC con imagen del lote entre desde y hasta (ambas inclusive), ordenadas y sin repetir."""
    milisegundos = imagenes_del_lote(lote, desde, fin_exclusivo(hasta)).aggregate_array("system:time_start").getInfo()
    return sorted({datetime.fromtimestamp(ms / 1000, tz=timezone.utc).date() for ms in milisegundos})


def listar_imagenes(
    lote: ee.Geometry, desde: date, hasta: date, interior: ee.Geometry | None = None
) -> dict[str, list]:
    """Propiedades de las imágenes del lote entre desde y hasta (ambas inclusive, UTC).

    Devuelve un diccionario de listas paralelas (una por propiedad), pedido con un único getInfo():
    aggregate_array junta una propiedad de todas las imágenes del lado del servidor.
    Con 'interior', suma 'despejado_pct': el % de ese interior despejado según Cloud Score+ (HU-08).
    """
    # Import local: nubes no depende de sentinel2, pero así queda explícito que es opcional.
    from satag.nubes import con_porcentaje_despejado

    coleccion = imagenes_del_lote(lote, desde, fin_exclusivo(hasta))
    propiedades = dict(PROPIEDADES_LISTADO)
    if interior is not None:
        coleccion = con_porcentaje_despejado(coleccion, interior)
        propiedades["despejado_pct"] = "despejado_pct"
    return ee.Dictionary({
        nombre: coleccion.aggregate_array(propiedad) for nombre, propiedad in propiedades.items()
    }).getInfo()
