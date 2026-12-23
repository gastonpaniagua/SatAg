"""Serie temporal del NDVI medio de un lote (HU-13).

Se calcula en Earth Engine para todas las imágenes en un único pedido. Usa los mismos píxeles y la misma
máscara que el análisis de una fecha (ndvi.ndvi_del_lote): los dos dan el mismo NDVI medio.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timezone

import ee

from satag.estadisticas import MINIMO_VALIDO_PCT
from satag.ndvi import BUFFER_INTERIOR_M, ndvi_y_validez
from satag.nubes import BANDA_CLOUD_SCORE, COLECCION_CLOUD_SCORE, UMBRAL_DESPEJADO
from satag.sentinel2 import BANDA_ROJO, fin_exclusivo, imagenes_del_lote

# Nombre en la respuesta → propiedad de la imagen en Earth Engine.
PROPIEDADES_SERIE = {
    "id": "system:index",
    "fecha_ms": "system:time_start",
    "tiene_cloud_score": "tiene_cloud_score",
    "pixeles_total": "dentro",
    "pixeles_validos": "valido",
    "suma_ndvi": "suma_ndvi",
}


@dataclass(frozen=True)
class PuntoSerie:
    """El lote en una imagen: cuánto se ve y su NDVI medio."""

    id_imagen: str
    adquirida_utc: datetime
    tiene_cloud_score: bool
    pixeles_total: int
    pixeles_validos: int
    ndvi_medio: float | None  # None si no hay ningún píxel válido

    @property
    def porcentaje_valido(self) -> float:
        return 100 * self.pixeles_validos / self.pixeles_total if self.pixeles_total else 0.0


def armar_serie(datos: Mapping[str, Sequence]) -> list[PuntoSerie]:
    """Convierte las listas paralelas de Earth Engine en puntos. Si tienen distinto largo, es un error."""
    columnas = [datos[nombre] for nombre in PROPIEDADES_SERIE]
    return [
        PuntoSerie(
            id_imagen=id_imagen,
            adquirida_utc=datetime.fromtimestamp(fecha_ms / 1000, tz=timezone.utc),
            tiene_cloud_score=bool(tiene_cloud_score),
            pixeles_total=round(total),
            pixeles_validos=round(validos),
            ndvi_medio=suma / validos if validos else None,
        )
        for id_imagen, fecha_ms, tiene_cloud_score, total, validos, suma in zip(*columnas, strict=True)
    ]


def puntos_utiles(serie: Sequence[PuntoSerie], minimo_pct: float = MINIMO_VALIDO_PCT) -> list[PuntoSerie]:
    """Los puntos con suficiente superficie del lote a la vista: el mismo mínimo que el análisis (D21)."""
    return [p for p in serie if p.ndvi_medio is not None and p.porcentaje_valido >= minimo_pct]


def con_suma_de_ndvi(coleccion: ee.ImageCollection, lote: ee.Geometry, interior: ee.Geometry) -> ee.ImageCollection:
    """Agrega a cada imagen cuántos píxeles tiene el lote, cuántos son válidos y la suma de su NDVI.

    La colección ya tiene que venir vinculada con Cloud Score+. Si a una imagen le falta, queda con 0 píxeles
    válidos y tiene_cloud_score en falso: no se usa sin máscara de nubes.
    """

    def agregar(imagen: ee.Image) -> ee.Image:
        # Si la banda de Cloud Score+ ya está, la agregada queda con otro nombre y no se usa.
        # Si falta, ocupa su lugar con puntaje 0: todo tapado.
        puntaje = imagen.addBands(ee.Image(0).rename(BANDA_CLOUD_SCORE)).select(BANDA_CLOUD_SCORE)
        bandas = ndvi_y_validez(imagen.updateMask(puntaje.gte(UMBRAL_DESPEJADO)), interior)
        suma = bandas.select("ndvi").toDouble().multiply(bandas.select("valido")).rename("suma_ndvi")
        # Cada píxel tiene que contar entero, como en el análisis local. Por eso se suma sobre el lote completo
        # ('dentro' ya elige los del interior) y sin ponderar: si se pierden las dos cosas, el borde pesa menos.
        sumas = bandas.select(["dentro", "valido"]).addBands(suma).reduceRegion(
            reducer=ee.Reducer.sum().unweighted(),
            geometry=lote,
            crs=imagen.select(BANDA_ROJO).projection(),
        )
        return imagen.set(sumas).set("tiene_cloud_score", imagen.bandNames().contains(BANDA_CLOUD_SCORE))

    return coleccion.map(agregar)


def serie_ndvi(lote: ee.Geometry, desde: date, hasta: date) -> list[PuntoSerie]:
    """Todas las imágenes del lote entre dos fechas UTC (ambas inclusive), en orden, con un solo getInfo() (D16).

    Incluye las tapadas por nubes: puntos_utiles() deja solo las que sirven.
    """
    coleccion = imagenes_del_lote(lote, desde, fin_exclusivo(hasta)).linkCollection(
        ee.ImageCollection(COLECCION_CLOUD_SCORE), [BANDA_CLOUD_SCORE]
    )
    medidas = con_suma_de_ndvi(coleccion, lote, lote.buffer(-BUFFER_INTERIOR_M, maxError=1))
    return armar_serie(ee.Dictionary({
        nombre: medidas.aggregate_array(propiedad) for nombre, propiedad in PROPIEDADES_SERIE.items()
    }).getInfo())
