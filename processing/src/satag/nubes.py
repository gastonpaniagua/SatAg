"""Máscara de nubes y sombras con Cloud Score+ (HU-07, decisión D20).

Cloud Score+ le da a cada píxel de 10 m un puntaje de 0 (tapado) a 1 (despejado) y detecta
nubes y también sombras de nubes. Sus imágenes tienen el mismo system:index que las de
Sentinel-2, así que se vinculan por ID (verificado en el catálogo de Earth Engine el 2026-12-01).
"""

import ee

COLECCION_CLOUD_SCORE = "GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED"
# cs_cdf: probabilidad de que el píxel esté despejado, estimada con la historia de ese lugar.
BANDA_CLOUD_SCORE = "cs_cdf"
# Umbral del ejemplo oficial. La documentación indica que entre 0,50 y 0,65 suele funcionar bien;
# más alto elimina también neblina, nubes finas y sombras de cirros.
UMBRAL_DESPEJADO = 0.60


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


def enmascarar_nubes(imagen: ee.Image, id_imagen: str) -> ee.Image:
    """Enmascara los píxeles con cs_cdf menor al umbral.

    Donde Cloud Score+ no tiene dato, gte() da un píxel enmascarado y updateMask lo deja
    fuera: ante la duda, el píxel no se usa.
    """
    puntaje = ee.Image(f"{COLECCION_CLOUD_SCORE}/{id_imagen}").select(BANDA_CLOUD_SCORE)
    return imagen.updateMask(puntaje.gte(UMBRAL_DESPEJADO))
