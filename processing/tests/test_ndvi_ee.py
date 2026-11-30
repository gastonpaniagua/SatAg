"""Tests de integración de HU-04 contra Earth Engine en vivo (lote real, imagen del 9/11/2026).

Valores observados el 2026-11-30: 8361 píxeles válidos, NDVI entre 0,007 y 0,628, mediana 0,179.
"""

from datetime import date, datetime, timezone

import numpy as np
import pytest

from conftest import CARPETA_DATA
from satag.lotes import a_geometria_ee, leer_anillo
from satag.ndvi import ndvi_del_lote
from satag.sentinel2 import SinImagenError

pytestmark = pytest.mark.ee

FECHA = date(2026, 11, 9)


@pytest.fixture(scope="module")
def resultado(earth_engine):
    """Se calcula una sola vez para todos los tests del módulo (es la misma consulta)."""
    _, anillo = leer_anillo(CARPETA_DATA / "lote-arroyo-cabral-01.geojson")
    return ndvi_del_lote(a_geometria_ee(anillo), FECHA)


def test_ca2_solo_cuenta_el_interior_del_lote(resultado):
    validos = np.count_nonzero(~np.isnan(resultado.valores))
    # Interior de 83,73 ha = 8373 píxeles de 100 m²; se cuenta por el centro del píxel, por eso ± 1 %.
    assert validos == pytest.approx(8373, rel=0.01)
    # Sin nubes en esta imagen: todos los píxeles del interior tienen dato.
    assert resultado.dentro.sum() == validos
    # Las esquinas de la ventana caen fuera del lote.
    esquinas = resultado.valores[[0, 0, -1, -1], [0, -1, 0, -1]]
    assert np.isnan(esquinas).all()


def test_ca3_valores_entre_menos_uno_y_uno(resultado):
    valores = resultado.valores[~np.isnan(resultado.valores)]
    assert valores.min() >= -1 and valores.max() <= 1
    # Con las bandas en el orden correcto, un lote (suelo o vegetación) da NDVI positivo:
    # en esta imagen el mínimo observado es 0,007.
    assert np.median(valores) > 0


def test_ca4_grilla_nativa_utm_20_sur_de_10_m(resultado):
    ventana = resultado.ventana
    assert ventana.crs == "EPSG:32720"
    assert ventana.transform[0] == 10 and ventana.transform[4] == -10
    # Alineada a la grilla del tile (origen x = 399960, y = 6500020): sin remuestreo.
    assert (ventana.transform[2] - 399960) % 10 == 0
    assert (ventana.transform[5] - 6500020) % 10 == 0
    assert resultado.valores.shape == (ventana.alto, ventana.ancho)


def test_ca5_registra_id_y_hora_utc_de_la_imagen(resultado):
    assert resultado.id_imagen == "20261109T140751_20261109T142026_T20HMK"
    assert resultado.adquirida_utc.tzinfo == timezone.utc
    assert resultado.adquirida_utc.replace(second=0, microsecond=0) == datetime(2026, 11, 9, 14, 21, tzinfo=timezone.utc)


def test_ca3_los_pixeles_enmascarados_no_son_validos(earth_engine, resultado):
    # Se enmascara a propósito la mitad más clara del lote (B4 por encima de 1320, cerca de su mediana)
    # para simular lo que harán las nubes en la Etapa 3: esos píxeles no deben contar como válidos.
    from satag.ndvi import bajar_pixeles, ndvi_y_validez
    from satag.sentinel2 import imagen_por_id

    _, anillo = leer_anillo(CARPETA_DATA / "lote-arroyo-cabral-01.geojson")
    interior = a_geometria_ee(anillo).buffer(-10, maxError=1)
    imagen = imagen_por_id(resultado.id_imagen)
    enmascarada = imagen.updateMask(imagen.select("B4").lt(1320))

    pixeles = bajar_pixeles(ndvi_y_validez(enmascarada, interior), resultado.ventana)

    validos = int(pixeles["valido"].sum())
    total = np.count_nonzero(~np.isnan(resultado.valores))
    assert 0 < validos < 0.8 * total


def test_sin_imagen_esa_fecha_lanza_error(earth_engine):
    _, anillo = leer_anillo(CARPETA_DATA / "lote-arroyo-cabral-01.geojson")
    with pytest.raises(SinImagenError):
        ndvi_del_lote(a_geometria_ee(anillo), date(2026, 11, 10))


def test_hu05_estadisticas_del_lote_real(resultado):
    # HU-05 CA1 y CA2 con datos reales. Valores observados el 2026-11-30 (sin nubes sobre el lote).
    from satag.estadisticas import calcular_estadisticas

    e = calcular_estadisticas(resultado.valores, resultado.dentro)

    assert e.pixeles_total == e.pixeles_validos == 8361
    assert e.p50 == pytest.approx(0.179, abs=0.002)
    assert e.p10 < e.p50 < e.p90
