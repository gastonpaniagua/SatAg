"""Comprueba que el paquete satag está instalado y sus módulos se importan."""

import importlib

import pytest

MODULOS = [
    "satag.conexion",
    "satag.lotes",
    "satag.sentinel2",
    "satag.nubes",
    "satag.ndvi",
    "satag.estadisticas",
    "satag.anomalias",
    "satag.poligonos",
    "satag.serie",
    "satag.grafico",
    "satag.ver_serie",
    "satag.diferencia",
    "satag.comparar_fechas",
    "satag.analisis",
    "satag.cola",
    "satag.worker",
    "satag.mapa",
    "satag.analizar_ndvi",
    "satag.comparar_mascaras",
    "satag.inspeccionar_lote",
    "satag.buscar_imagenes",
    "satag.ver_imagen",
    "satag.probar_conexion",
]


@pytest.mark.parametrize("modulo", MODULOS)
def test_el_modulo_se_importa(modulo):
    importlib.import_module(modulo)


def test_la_coleccion_es_sentinel2_superficie_armonizada():
    from satag.sentinel2 import COLECCION_S2

    assert COLECCION_S2 == "COPERNICUS/S2_SR_HARMONIZED"
