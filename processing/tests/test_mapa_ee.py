"""Test de integración de HU-06 CA4: límites geográficos reales del lote (imagen del 9/11/2026)."""

from datetime import date

import pytest

from conftest import CARPETA_DATA
from satag.lotes import a_geometria_ee, leer_anillo
from satag.mapa import limites_geograficos
from satag.ndvi import ndvi_del_lote

pytestmark = pytest.mark.ee


def test_ca4_limites_contienen_al_lote_y_el_desvio_es_menor_a_medio_pixel(earth_engine):
    _, anillo = leer_anillo(CARPETA_DATA / "lote-arroyo-cabral-01.geojson")
    resultado = ndvi_del_lote(a_geometria_ee(anillo), date(2026, 11, 9))

    limites = limites_geograficos(resultado.ventana)

    lons = [lon for lon, _ in anillo]
    lats = [lat for _, lat in anillo]
    # La caja cubre el interior del lote (el borde de 10 m puede quedar apenas afuera).
    assert limites.oeste < sum(lons) / len(lons) < limites.este
    assert limites.sur < sum(lats) / len(lats) < limites.norte
    # Grilla UTM vs. caja lat/lon: medido el 2026-11-30, unos 4 m (medio píxel = 5 m).
    assert limites.desvio_max_m < 5
