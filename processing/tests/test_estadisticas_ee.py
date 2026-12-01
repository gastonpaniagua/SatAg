"""Test de integración de HU-05 CA4: validación agronómica del NDVI con dos lotes reales.

Misma imagen (9/11/2026): arroyo-cabral-01 sin cultivo visible y su vecino norte, un círculo de riego
con cultivo verde. Valores observados el 2026-11-30: media 0,183 (lote) y 0,793 (vecino).
"""

from datetime import date

import pytest

from conftest import CARPETA_DATA
from satag.estadisticas import calcular_estadisticas
from satag.lotes import a_geometria_ee, leer_anillo
from satag.ndvi import ndvi_del_lote

pytestmark = pytest.mark.ee

FECHA = date(2026, 11, 9)


def estadisticas_de(nombre_archivo: str):
    _, anillo = leer_anillo(CARPETA_DATA / nombre_archivo)
    resultado = ndvi_del_lote(a_geometria_ee(anillo), FECHA)
    return calcular_estadisticas(resultado.valores, resultado.dentro)


def test_ca4_el_lote_sin_cultivo_tiene_menor_ndvi_que_el_vecino_con_cultivo(earth_engine):
    lote = estadisticas_de("lote-arroyo-cabral-01.geojson")
    vecino = estadisticas_de("lote-arroyo-cabral-vecino-norte.geojson")

    assert lote.media < vecino.media
    # Además, las distribuciones no se tocan: el 90 % del lote queda por debajo del 10 % del vecino.
    assert lote.p90 < vecino.p10
