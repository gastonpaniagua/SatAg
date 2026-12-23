"""Test de integración de HU-14: diferencia entre dos fechas reales. Valores observados el 2026-12-23."""

from datetime import date

import pytest

from conftest import CARPETA_DATA
from satag.diferencia import calcular_diferencia
from satag.estadisticas import calcular_estadisticas
from satag.lotes import a_geometria_ee, leer_anillo
from satag.ndvi import ndvi_del_lote

pytestmark = pytest.mark.ee


def test_ca1_diferencia_real_con_una_fecha_parcialmente_tapada(earth_engine):
    _, anillo = leer_anillo(CARPETA_DATA / "lote-arroyo-cabral-01.geojson")
    lote = a_geometria_ee(anillo)
    # Dos satélites distintos (2A y 2B): también comprueba que comparten la grilla.
    septiembre, octubre = ndvi_del_lote(lote, date(2026, 9, 2)), ndvi_del_lote(lote, date(2026, 10, 5))

    d = calcular_diferencia(septiembre, octubre)
    e = calcular_estadisticas(d.valores, d.dentro)

    assert (e.pixeles_total, e.pixeles_validos) == (8361, 7421)  # manda la fecha con nubes
    assert e.media == pytest.approx(-0.65, abs=0.01)
