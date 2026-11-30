"""Tests unitarios de las constantes y la grilla de Sentinel-2 (HU-04 CA1 y CA4). No usan Earth Engine.

imagen_por_id no se testea acá: crear un ee.Image ya exige Earth Engine inicializado.
La cubren los tests de test_sentinel2_ee.py.
"""

from satag.sentinel2 import BANDA_NIR, BANDA_ROJO, ESCALA_REFLECTANCIA, Grilla


def test_ca1_bandas_del_ndvi_rojo_b4_e_infrarrojo_b8():
    assert (BANDA_ROJO, BANDA_NIR) == ("B4", "B8")


def test_ca1_la_reflectancia_viene_multiplicada_por_10000():
    assert ESCALA_REFLECTANCIA == 0.0001
    assert 1320 * ESCALA_REFLECTANCIA == 0.132  # 13,2 % de la luz reflejada


def test_ca4_la_resolucion_sale_del_primer_valor_de_la_transformacion():
    grilla = Grilla(crs="EPSG:32720", transform=(10, 0, 399960, 0, -10, 6500020))
    assert grilla.resolucion_m == 10
