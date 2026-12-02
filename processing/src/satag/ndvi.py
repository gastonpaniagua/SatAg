"""Cálculo del NDVI de un lote y descarga de sus píxeles a NumPy (HU-04).

El NDVI se calcula en Earth Engine y los píxeles se bajan en la grilla nativa de la imagen
(sin remuestrear). Las estadísticas se calculan después, localmente (D6).
"""

import math
from dataclasses import dataclass
from datetime import date, datetime, timezone

import ee
import numpy as np

from satag.nubes import enmascarar_nubes, ids_con_cloud_score, verificar_cloud_score
from satag.sentinel2 import (
    BANDA_NIR,
    BANDA_ROJO,
    Grilla,
    SinImagenError,
    fin_exclusivo,
    grilla_de_banda,
    imagen_por_id,
    imagenes_del_lote,
)

BUFFER_INTERIOR_M = 10  # descarta la franja del borde: píxeles mixtos con camino o alambrado


@dataclass(frozen=True)
class Ventana:
    """Recorte de la grilla nativa que cubre el lote: dónde empieza y cuántos píxeles tiene."""

    crs: str
    transform: tuple[float, ...]  # [escala_x, 0, x_esquina, 0, -escala_y, y_esquina]
    ancho: int
    alto: int


@dataclass(frozen=True)
class NdviLote:
    """NDVI de un lote en una fecha: un valor por píxel (NaN = fuera del lote o sin datos).

    'dentro' marca los píxeles del interior del lote, tengan dato o no: así se distingue
    "fuera del lote" de "dentro pero sin dato" (por ejemplo, tapado por una nube).
    """

    valores: np.ndarray
    dentro: np.ndarray
    ventana: Ventana
    id_imagen: str
    adquirida_utc: datetime


def ventana_para_caja(caja: tuple[float, float, float, float], grilla: Grilla) -> Ventana:
    """Ventana alineada a la grilla nativa que cubre por completo la caja (xmin, ymin, xmax, ymax).

    Los bordes se "estiran" hacia afuera hasta el borde de píxel más cercano (floor/ceil),
    así los píxeles de la ventana son exactamente los de la imagen original: no hay remuestreo.
    En UTM las filas crecen hacia el sur, por eso la escala en y es negativa.
    """
    xmin, ymin, xmax, ymax = caja
    escala_x, _, x0, _, escala_y, y0 = grilla.transform
    col_ini = math.floor((xmin - x0) / escala_x)
    col_fin = math.ceil((xmax - x0) / escala_x)
    fila_ini = math.floor((ymax - y0) / escala_y)
    fila_fin = math.ceil((ymin - y0) / escala_y)
    return Ventana(
        crs=grilla.crs,
        transform=(escala_x, 0, x0 + col_ini * escala_x, 0, escala_y, y0 + fila_ini * escala_y),
        ancho=col_fin - col_ini,
        alto=fila_fin - fila_ini,
    )


def aplicar_validez(ndvi: np.ndarray, valido: np.ndarray) -> np.ndarray:
    """Pone NaN donde el píxel no es válido. Un NDVI de 0 válido sigue siendo 0 (no es "sin datos")."""
    return np.where(valido.astype(bool), ndvi, np.nan).astype(np.float32)


def ndvi_y_validez(imagen: ee.Image, interior: ee.Geometry) -> ee.Image:
    """Imagen de tres bandas: 'ndvi' (0 donde no hay dato), 'dentro' y 'valido' (1 = sí).

    'dentro': el centro del píxel cae en el interior del lote (paint rasteriza así).
    'valido': está dentro y el NDVI se pudo calcular (no está enmascarado, por ejemplo por nubes:
    ver nubes.enmascarar_nubes).
    Se usa una banda explícita de validez en vez de un valor "mágico" (como -9999) que podría
    confundirse con un dato.
    """
    # NDVI = (B8 - B4) / (B8 + B4). normalizedDifference enmascara los píxeles donde no se puede calcular.
    ndvi = imagen.normalizedDifference([BANDA_NIR, BANDA_ROJO]).rename("ndvi")
    dentro = ee.Image(0).byte().paint(ee.FeatureCollection([ee.Feature(interior)]), 1).rename("dentro")
    # unmask(0): donde la máscara misma no tiene dato, el píxel cuenta como no válido. Es defensivo:
    # hoy computePixels ya devuelve 0 en esos píxeles (la mutación que lo quita no cambia los tests),
    # pero ese comportamiento no está documentado, así que no dependemos de él.
    valido = dentro.And(ndvi.mask()).unmask(0).rename("valido").toByte()
    return ndvi.unmask(0).addBands(dentro).addBands(valido)


def bajar_pixeles(expresion: ee.Image, ventana: Ventana) -> np.ndarray:
    """Baja los píxeles de la ventana a un arreglo estructurado de NumPy (un campo por banda)."""
    return ee.data.computePixels({
        "expression": expresion,
        "fileFormat": "NUMPY_NDARRAY",
        "grid": {
            "dimensions": {"width": ventana.ancho, "height": ventana.alto},
            "affineTransform": {
                "scaleX": ventana.transform[0], "shearX": 0, "translateX": ventana.transform[2],
                "shearY": 0, "scaleY": ventana.transform[4], "translateY": ventana.transform[5],
            },
            "crsCode": ventana.crs,
        },
    })


@dataclass(frozen=True)
class ImagenDelLote:
    """La imagen de una fecha, todavía sin máscara de nubes, lista para recortar al lote."""

    id_imagen: str
    adquirida_utc: datetime
    imagen: ee.Image
    interior: ee.Geometry
    ventana: Ventana


def preparar_imagen_del_lote(
    lote: ee.Geometry, fecha: date, buffer_interior_m: float = BUFFER_INTERIOR_M
) -> ImagenDelLote:
    """Busca la imagen de la fecha, verifica que tenga Cloud Score+ y arma la ventana del lote.

    Lanza SinImagenError si no hay imagen y SinCloudScoreError si no tiene Cloud Score+.
    """
    coleccion = imagenes_del_lote(lote, fecha, fin_exclusivo(fecha))
    datos = ee.Dictionary({
        "id": coleccion.aggregate_array("system:index"),
        "fecha_ms": coleccion.aggregate_array("system:time_start"),
        "ids_cloud_score": ids_con_cloud_score(coleccion),
    }).getInfo()
    if not datos["id"]:
        raise SinImagenError(f"No hay imagen Sentinel-2 del lote el {fecha}.")
    id_imagen = datos["id"][0]
    verificar_cloud_score(id_imagen, datos["ids_cloud_score"])
    imagen = imagen_por_id(id_imagen)

    # Grilla nativa de la banda roja (B4 y B8 comparten grilla: verificado en el Paso 14).
    grilla = grilla_de_banda(imagen, BANDA_ROJO)
    interior = lote.buffer(-buffer_interior_m, maxError=1)
    # Caja del interior en metros de la proyección nativa (ee.Projection sin escala = unidades del CRS).
    coords = interior.bounds(maxError=1, proj=ee.Projection(grilla.crs)).coordinates().getInfo()[0]
    xs, ys = [p[0] for p in coords], [p[1] for p in coords]
    return ImagenDelLote(
        id_imagen=id_imagen,
        adquirida_utc=datetime.fromtimestamp(datos["fecha_ms"][0] / 1000, tz=timezone.utc),
        imagen=imagen,
        interior=interior,
        ventana=ventana_para_caja((min(xs), min(ys), max(xs), max(ys)), grilla),
    )


def ndvi_del_lote(lote: ee.Geometry, fecha: date, buffer_interior_m: float = BUFFER_INTERIOR_M) -> NdviLote:
    """Calcula el NDVI del lote en una fecha, sin nubes ni sombras, y baja sus píxeles."""
    preparada = preparar_imagen_del_lote(lote, fecha, buffer_interior_m)
    # Los píxeles con nubes o sombras quedan enmascarados: ndvi_y_validez los marca como no válidos.
    imagen = enmascarar_nubes(preparada.imagen, preparada.id_imagen)
    pixeles = bajar_pixeles(ndvi_y_validez(imagen, preparada.interior), preparada.ventana)
    return NdviLote(
        valores=aplicar_validez(pixeles["ndvi"], pixeles["valido"]),
        dentro=pixeles["dentro"].astype(bool),
        ventana=preparada.ventana,
        id_imagen=preparada.id_imagen,
        adquirida_utc=preparada.adquirida_utc,
    )
