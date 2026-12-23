"""Test de integración de HU-10 con NDVI real (D22). Valores observados el 2026-12-23."""

from datetime import date

import pytest

from conftest import CARPETA_DATA
from satag.anomalias import detectar_anomalias
from satag.lotes import a_geometria_ee, leer_anillo
from satag.ndvi import ndvi_del_lote

pytestmark = pytest.mark.ee


@pytest.mark.parametrize(
    "archivo, fecha, baja_pct, alta_pct",
    [
        # Lote parejo sin cultivo: solo resalta lo verde junto al casco.
        pytest.param("lote-arroyo-cabral-01.geojson", date(2026, 11, 9), 0.0, 1.4, id="lote-parejo"),
        # Vecino desparejo: una zona baja grande y otra alta más chica.
        pytest.param("lote-arroyo-cabral-vecino-norte.geojson", date(2026, 9, 2), 13.8, 2.3, id="vecino-desparejo"),
    ],
)
def test_ca2_anomalias_bajas_y_altas_en_lotes_reales(earth_engine, archivo, fecha, baja_pct, alta_pct):
    _, anillo = leer_anillo(CARPETA_DATA / archivo)
    ndvi = ndvi_del_lote(a_geometria_ee(anillo), fecha)

    a = detectar_anomalias(ndvi.valores, ndvi.dentro)

    validos = (ndvi.dentro.astype(bool) & (ndvi.valores == ndvi.valores)).sum()  # NaN != NaN
    assert 100 * a.baja.sum() / validos == pytest.approx(baja_pct, abs=0.1)
    assert 100 * a.alta.sum() / validos == pytest.approx(alta_pct, abs=0.1)
