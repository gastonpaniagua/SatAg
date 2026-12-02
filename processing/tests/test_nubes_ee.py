"""Tests de integración de HU-07 CA1 y CA2 con tres fechas reales del lote de Arroyo Cabral.

Porcentaje del lote despejado medido el 2026-12-01 con Cloud Score+ (cs_cdf >= 0,60):
09/11/2026 = 100 %, 12/10/2026 = 0 %, 10/09/2026 = 51,8 % (promedio ponderado por área;
el conteo por centro de píxel puede diferir un poco, por eso el rango).
"""

from datetime import date

import pytest

from conftest import CARPETA_DATA
from satag.estadisticas import calcular_estadisticas
from satag.lotes import a_geometria_ee, leer_anillo
from satag.ndvi import ndvi_del_lote

pytestmark = pytest.mark.ee


def estadisticas_del_lote(fecha: date):
    _, anillo = leer_anillo(CARPETA_DATA / "lote-arroyo-cabral-01.geojson")
    resultado = ndvi_del_lote(a_geometria_ee(anillo), fecha)
    return calcular_estadisticas(resultado.valores, resultado.dentro)


def test_ca2_fecha_despejada_todo_el_lote_es_valido(earth_engine):
    e = estadisticas_del_lote(date(2026, 11, 9))
    assert e.pixeles_total == e.pixeles_validos == 8361


def test_ca2_fecha_nublada_ningun_pixel_es_valido_pero_el_lote_se_cuenta(earth_engine):
    e = estadisticas_del_lote(date(2026, 10, 12))
    assert e.pixeles_total == 8361  # el lote sigue ahí, aunque esté tapado
    assert e.pixeles_validos == 0
    assert e.media is None


def test_ca2_fecha_parcial_cerca_de_la_mitad_del_lote_es_valida(earth_engine):
    e = estadisticas_del_lote(date(2026, 9, 10))
    assert e.pixeles_total == 8361
    assert 40 < e.porcentaje_valido < 65
