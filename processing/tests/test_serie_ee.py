"""Tests de integración de la serie temporal (HU-13) contra Earth Engine. Valores observados el 2026-12-23."""

from datetime import date

import ee
import pytest

from conftest import CARPETA_DATA
from satag.estadisticas import calcular_estadisticas
from satag.lotes import a_geometria_ee, leer_anillo
from satag.ndvi import ndvi_del_lote
from satag.sentinel2 import imagenes_del_lote
from satag.serie import con_suma_de_ndvi, puntos_utiles, serie_ndvi

pytestmark = pytest.mark.ee


@pytest.fixture
def lote_real(earth_engine):
    _, anillo = leer_anillo(CARPETA_DATA / "lote-arroyo-cabral-01.geojson")
    return a_geometria_ee(anillo)


def test_ca1_serie_real_solo_con_imagenes_validas_en_un_solo_pedido(lote_real, monkeypatch):
    pedidos = []
    original = ee.data.computeValue
    monkeypatch.setattr(ee.data, "computeValue", lambda objeto: pedidos.append(1) or original(objeto))

    serie = serie_ndvi(lote_real, date(2026, 9, 2), date(2026, 10, 5))

    assert len(pedidos) == 1
    assert len(serie) == 9  # incluye el primer día y el último
    assert [(p.adquirida_utc.date(), round(p.ndvi_medio, 3)) for p in puntos_utiles(serie)] == [
        (date(2026, 9, 2), 0.841),
        (date(2026, 9, 15), 0.438),
        (date(2026, 9, 22), 0.274),
        (date(2026, 9, 25), 0.233),
        (date(2026, 10, 5), 0.194),
    ]


def test_ca1_coincide_con_el_analisis_de_una_fecha(lote_real):
    fecha = date(2026, 10, 5)  # con una parte del lote tapada: también se compara la máscara
    analisis = ndvi_del_lote(lote_real, fecha)
    esperado = calcular_estadisticas(analisis.valores, analisis.dentro)

    (punto,) = serie_ndvi(lote_real, fecha, fecha)

    assert punto.id_imagen == analisis.id_imagen
    assert (punto.pixeles_total, punto.pixeles_validos) == (esperado.pixeles_total, esperado.pixeles_validos)
    assert punto.ndvi_medio == pytest.approx(esperado.media, abs=1e-6)


def test_una_imagen_sin_cloud_score_no_aporta_pixeles_validos(lote_real):
    # Sin vincular Cloud Score+, la imagen queda como una muy reciente que todavía no lo tiene.
    sin_vincular = imagenes_del_lote(lote_real, date(2026, 11, 9), date(2026, 11, 10))

    imagen = con_suma_de_ndvi(sin_vincular, lote_real, lote_real.buffer(-10, maxError=1)).first()

    datos = imagen.toDictionary(["tiene_cloud_score", "dentro", "valido"]).getInfo()
    assert not datos["tiene_cloud_score"]
    assert (datos["dentro"], datos["valido"]) == (8361, 0)
