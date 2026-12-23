"""Tests de integración de HU-04 CA1 y CA4: bandas y proyección nativa verificadas en Earth Engine.

Imagen de referencia: la del 9/11/2026 sobre el lote de Arroyo Cabral (tile 20HMK).
"""

from datetime import date

import pytest

from conftest import CARPETA_DATA
from satag.lotes import a_geometria_ee, leer_anillo
from satag.sentinel2 import BANDA_NIR, BANDA_ROJO, fechas_con_imagen, grilla_de_banda, imagen_por_id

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


def test_hu19_fechas_con_imagen_del_lote_con_los_extremos_incluidos(earth_engine):
    _, anillo = leer_anillo(CARPETA_DATA / "lote-arroyo-cabral-01.geojson")

    fechas = fechas_con_imagen(a_geometria_ee(anillo), date(2026, 9, 2), date(2026, 9, 30))

    # Las mismas 8 fechas de CP-HU02-01: la primera y la última son los extremos del rango.
    assert [f.day for f in fechas] == [2, 5, 10, 15, 20, 22, 25, 30]
