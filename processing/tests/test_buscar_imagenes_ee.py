"""Tests de integración de HU-02 (CA1, CA2 y CA5) contra Earth Engine en vivo.

Usan rangos pasados y fijos; los valores esperados se observaron el 2026-11-29.
"""

from datetime import date

import pytest

from conftest import CARPETA_DATA
from satag.buscar_imagenes import armar_filas
from satag.lotes import a_geometria_ee, leer_anillo
from satag.sentinel2 import listar_imagenes

pytestmark = pytest.mark.ee


@pytest.fixture
def lote_real():
    _, anillo = leer_anillo(CARPETA_DATA / "lote-arroyo-cabral-01.geojson")
    return a_geometria_ee(anillo)


def test_ca1_ca2_septiembre_2026_tiene_8_imagenes_ordenadas_e_incluye_el_ultimo_dia(earth_engine, lote_real):
    filas = armar_filas(listar_imagenes(lote_real, date(2026, 9, 1), date(2026, 9, 30)))

    assert len(filas) == 8
    fechas = [f.adquirida_utc for f in filas]
    assert fechas == sorted(fechas)
    assert {f.tile for f in filas} == {"20HMK"}
    assert fechas[0].date() == date(2026, 9, 2)
    assert fechas[-1].date() == date(2026, 9, 30)  # la fecha final es inclusiva


def test_ca5_un_dia_sin_pasada_devuelve_lista_vacia(earth_engine, lote_real):
    assert armar_filas(listar_imagenes(lote_real, date(2026, 11, 10), date(2026, 11, 10))) == []
