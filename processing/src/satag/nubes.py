"""Máscara de nubes y sombras con Cloud Score+ (HU-07, decisión D20).

Cloud Score+ le da a cada píxel de 10 m un puntaje de 0 (tapado) a 1 (despejado) y detecta
nubes y también sombras de nubes. Sus imágenes tienen el mismo system:index que las de
Sentinel-2, así que se vinculan por ID (verificado en el catálogo de Earth Engine el 2026-12-01).
"""

from dataclasses import dataclass

import ee
import numpy as np

COLECCION_CLOUD_SCORE = "GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED"
# cs_cdf: probabilidad de que el píxel esté despejado, estimada con la historia de ese lugar.
BANDA_CLOUD_SCORE = "cs_cdf"
# Umbral del ejemplo oficial. La documentación indica que entre 0,50 y 0,65 suele funcionar bien;
# más alto elimina también neblina, nubes finas y sombras de cirros.
UMBRAL_DESPEJADO = 0.60

# SCL (Scene Classification, 20 m) viene en cada imagen L2A. Clases de nube o sombra según el catálogo:
# 3 = sombra de nube, 8 = nube de probabilidad media, 9 = nube de probabilidad alta, 10 = cirro.
CLASES_SCL_NUBE_O_SOMBRA = (3, 8, 9, 10)


class SinCloudScoreError(LookupError):
    """La imagen no tiene Cloud Score+: no se analiza sin máscara de nubes (HU-07 CA3)."""


def verificar_cloud_score(id_imagen: str, ids_con_cloud_score: list[str]) -> None:
    """Corta si la imagen no figura en Cloud Score+ (por ejemplo, una imagen muy reciente aún sin procesar)."""
    if id_imagen not in ids_con_cloud_score:
        raise SinCloudScoreError(
            f"La imagen {id_imagen} todavía no tiene Cloud Score+; no se analiza sin máscara de nubes."
        )


def ids_con_cloud_score(coleccion: ee.ImageCollection) -> ee.List:
    """IDs de la colección que tienen su imagen de Cloud Score+ (consulta del lado del servidor)."""
    ids = coleccion.aggregate_array("system:index")
    return (
        ee.ImageCollection(COLECCION_CLOUD_SCORE)
        .filter(ee.Filter.inList("system:index", ids))
        .aggregate_array("system:index")
    )


def despejado_cloud_score(id_imagen: str, umbral: float = UMBRAL_DESPEJADO) -> ee.Image:
    """1 = despejado según Cloud Score+ (cs_cdf >= umbral), 0 = nube o sombra; enmascarado si no hay dato."""
    puntaje = ee.Image(f"{COLECCION_CLOUD_SCORE}/{id_imagen}").select(BANDA_CLOUD_SCORE)
    return puntaje.gte(umbral)


def despejado_scl(imagen: ee.Image) -> ee.Image:
    """1 = despejado según la banda SCL de la imagen, 0 = clase de nube o sombra."""
    clases = list(CLASES_SCL_NUBE_O_SOMBRA)
    nube_o_sombra = imagen.select("SCL").remap(clases, [1] * len(clases), 0)
    return nube_o_sombra.Not()


def enmascarar_nubes(imagen: ee.Image, id_imagen: str) -> ee.Image:
    """Enmascara los píxeles con cs_cdf menor al umbral.

    Donde Cloud Score+ no tiene dato, gte() da un píxel enmascarado y updateMask lo deja
    fuera: ante la duda, el píxel no se usa.
    """
    return imagen.updateMask(despejado_cloud_score(id_imagen))


# Marca que viaja desde el servidor cuando una imagen no tiene Cloud Score+. Se convierte a None
# apenas llega a Python (ver buscar_imagenes.armar_filas): nunca se usa como un porcentaje.
SIN_CLOUD_SCORE = -1


def con_porcentaje_despejado(coleccion: ee.ImageCollection, interior: ee.Geometry) -> ee.ImageCollection:
    """Agrega a cada imagen la propiedad 'despejado_pct': % del interior del lote despejado según Cloud Score+.

    Se calcula en el servidor para toda la colección (HU-08): un solo getInfo() trae todos los valores.
    reduceRegion promedia la máscara 0/1 a 10 m en la proyección de la imagen; los píxeles del borde
    pesan según la parte que cae dentro del lote.
    """
    con_puntaje = coleccion.linkCollection(ee.ImageCollection(COLECCION_CLOUD_SCORE), [BANDA_CLOUD_SCORE])

    def agregar(imagen: ee.Image) -> ee.Image:
        despejado = imagen.select(BANDA_CLOUD_SCORE).gte(UMBRAL_DESPEJADO).unmask(0)
        promedio = despejado.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=interior,
            crs=imagen.select("B4").projection(),
            scale=10,
        ).values().get(0)
        porcentaje = ee.Algorithms.If(
            imagen.bandNames().contains(BANDA_CLOUD_SCORE),
            ee.Number(promedio).multiply(100),
            SIN_CLOUD_SCORE,
        )
        return imagen.set("despejado_pct", porcentaje)

    return con_puntaje.map(agregar)


@dataclass(frozen=True)
class ComparacionMascaras:
    """Cuántos píxeles del lote ve despejados cada método, y en cuántos coinciden."""

    pixeles_lote: int
    despejado_cloud_score: int
    despejado_scl: int
    coinciden: int  # los dos dicen lo mismo (despejado o tapado)
    solo_cloud_score: int  # despejado para Cloud Score+, nube o sombra para SCL
    solo_scl: int  # despejado para SCL, nube o sombra para Cloud Score+

    def porcentaje(self, cantidad: int) -> float:
        return 100 * cantidad / self.pixeles_lote if self.pixeles_lote else 0.0


def comparar_mascaras(dentro: np.ndarray, cloud_score: np.ndarray, scl: np.ndarray) -> ComparacionMascaras:
    """Compara las dos máscaras píxel a píxel, solo dentro del lote (arreglos de 0/1 de la misma forma)."""
    dentro = dentro.astype(bool)
    cs = cloud_score.astype(bool)[dentro]
    sc = scl.astype(bool)[dentro]
    return ComparacionMascaras(
        pixeles_lote=int(dentro.sum()),
        despejado_cloud_score=int(cs.sum()),
        despejado_scl=int(sc.sum()),
        coinciden=int((cs == sc).sum()),
        solo_cloud_score=int((cs & ~sc).sum()),
        solo_scl=int((~cs & sc).sum()),
    )
