"""Tests de integración de HU-04 CA1 y CA4: bandas y proyección nativa verificadas en Earth Engine.

Imagen de referencia: la del 9/11/2026 sobre el lote de Arroyo Cabral (tile 20HMK).
"""

import pytest

from satag.sentinel2 import BANDA_NIR, BANDA_ROJO, grilla_de_banda, imagen_por_id

pytestmark = pytest.mark.ee

ID_REFERENCIA = "20261109T140751_20261109T142026_T20HMK"


def test_ca4_rojo_y_nir_estan_en_utm_20_sur_a_10_m_y_en_la_misma_grilla(earth_engine):
    imagen = imagen_por_id(ID_REFERENCIA)

    rojo = grilla_de_banda(imagen, BANDA_ROJO)
    nir = grilla_de_banda(imagen, BANDA_NIR)

    assert rojo.crs == "EPSG:32720"  # UTM zona 20 Sur, la del tile 20HMK
    assert rojo.resolucion_m == 10
    # Misma grilla: cada píxel de B4 coincide con uno de B8, sin remuestrear para el NDVI.
    assert nir == rojo


def test_ca1_b8a_es_de_20_m_por_eso_el_nir_es_b8(earth_engine):
    assert grilla_de_banda(imagen_por_id(ID_REFERENCIA), "B8A").resolucion_m == 20
