"""Tests unitarios de las estadísticas del NDVI (HU-05: CA1, CA2 y CA3). Matrices fijas, sin Earth Engine.

Los valores esperados están calculados a mano en cada test.
"""

import numpy as np
import pytest

from satag.estadisticas import calcular_estadisticas

NAN = np.nan


def test_ca1_media_desvio_y_percentiles_calculados_a_mano():
    # Tres píxeles válidos: 0,1 - 0,2 - 0,3.
    valores = np.array([[0.1, 0.2], [0.3, NAN]], dtype=np.float32)
    dentro = np.array([[1, 1], [1, 0]], dtype=bool)

    e = calcular_estadisticas(valores, dentro)

    assert e.media == pytest.approx(0.2)
    # Desvío poblacional: raíz de ((0,1² + 0 + 0,1²) / 3) = 0,08165
    assert e.desvio == pytest.approx(0.0816497, rel=1e-5)
    # Interpolación lineal sobre [0,1 0,2 0,3]: p10 cae en la posición 0,2 → 0,1 + 0,2 × 0,1 = 0,12
    assert e.p10 == pytest.approx(0.12)
    assert e.p50 == pytest.approx(0.2)
    assert e.p90 == pytest.approx(0.28)


def test_ca1_con_datos_asimetricos_la_media_no_es_la_mediana():
    # Un píxel muy verde entre suelo desnudo: la media se corre hacia arriba, la mediana no.
    valores = np.array([[0.1, 0.1, 0.1, 0.9]], dtype=np.float32)
    dentro = np.ones((1, 4), dtype=bool)

    e = calcular_estadisticas(valores, dentro)

    assert e.media == pytest.approx(0.3)  # (0,1 × 3 + 0,9) / 4
    assert e.p50 == pytest.approx(0.1)


def test_ca2_cuenta_total_y_validos_distinguiendo_fuera_de_sin_dato():
    # Fila 1: dentro con dato, dentro SIN dato (nube), fuera del lote.
    valores = np.array([[0.4, NAN, NAN]], dtype=np.float32)
    dentro = np.array([[1, 1, 0]], dtype=bool)

    e = calcular_estadisticas(valores, dentro)

    assert e.pixeles_total == 2  # el de fuera del lote no cuenta
    assert e.pixeles_validos == 1  # el tapado no tiene dato
    assert e.porcentaje_valido == pytest.approx(50)
    assert e.media == pytest.approx(0.4)


def test_ca2_un_valor_fuera_del_lote_no_entra_en_las_estadisticas():
    # Un valor numérico en un píxel marcado como fuera del lote se ignora.
    valores = np.array([[0.2, 0.9]], dtype=np.float32)
    dentro = np.array([[1, 0]], dtype=bool)

    e = calcular_estadisticas(valores, dentro)

    assert (e.pixeles_total, e.pixeles_validos) == (1, 1)
    assert e.media == pytest.approx(0.2)


def test_ca3_sin_pixeles_validos_no_falla_y_devuelve_none():
    valores = np.full((2, 2), NAN, dtype=np.float32)
    dentro = np.ones((2, 2), dtype=bool)

    e = calcular_estadisticas(valores, dentro)

    assert (e.pixeles_total, e.pixeles_validos) == (4, 0)
    assert e.media is None and e.p50 is None
    assert e.porcentaje_valido == 0
