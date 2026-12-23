"""Test de integración de HU-11: polígonos y superficie de zonas reales. Valores observados el 2026-12-23."""

from datetime import date

import ee
import pytest

from conftest import CARPETA_DATA
from satag.anomalias import agrupar_en_zonas, detectar_anomalias
from satag.lotes import a_geometria_ee, leer_anillo
from satag.ndvi import ndvi_del_lote
from satag.poligonos import anillos_de_zona, medir_zonas

pytestmark = pytest.mark.ee


def test_ca1_zonas_del_vecino_con_superficie_ndvi_y_ubicacion(earth_engine):
    _, anillo = leer_anillo(CARPETA_DATA / "lote-arroyo-cabral-vecino-norte.geojson")
    lote = a_geometria_ee(anillo)
    ndvi = ndvi_del_lote(lote, date(2026, 9, 2))
    anomalias = detectar_anomalias(ndvi.valores, ndvi.dentro)
    zonas = {"baja": agrupar_en_zonas(anomalias.baja), "alta": agrupar_en_zonas(anomalias.alta)}

    baja, alta = medir_zonas(zonas, ndvi)

    assert (baja.tipo, alta.tipo) == ("baja", "alta")
    # 831 y 128 píxeles de 100 m²: la superficie geodésica difiere menos del 0,5 % de la suma de píxeles.
    assert baja.superficie_ha == pytest.approx(8.31, rel=0.005)
    assert alta.superficie_ha == pytest.approx(1.28, rel=0.005)
    assert baja.ndvi_medio < anomalias.mediana - 0.10
    assert alta.ndvi_medio > anomalias.mediana + 0.10

    # La conversión conserva los anillos (con sus huecos) y todos sus vértices.
    originales = anillos_de_zona(zonas["baja"][0].pixeles)
    assert [len(a) for a in baja.anillos] == [len(a) for a in originales]

    # Los polígonos caen dentro del lote (1 m de tolerancia).
    en_lote = [
        lote.buffer(1, maxError=0.1).contains(ee.Geometry.Polygon(z.anillos), maxError=0.1) for z in (baja, alta)
    ]
    assert ee.List(en_lote).getInfo() == [True, True]
