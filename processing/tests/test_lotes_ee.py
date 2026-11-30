"""Test de integración de HU-01 CA6: medidas del lote real calculadas por Earth Engine.

Necesita EE_PROJECT y credenciales; sin eso se saltea (ver conftest.py).
Los valores esperados se midieron el 2026-11-29 y se comparan con tolerancia.
"""

import pytest

from conftest import CARPETA_DATA
from satag.lotes import a_geometria_ee, leer_anillo, medir_lote

pytestmark = pytest.mark.ee


def test_ca6_medidas_geodesicas_del_lote_real(earth_engine):
    _, anillo = leer_anillo(CARPETA_DATA / "lote-arroyo-cabral-01.geojson")

    medidas = medir_lote(a_geometria_ee(anillo), buffer_interior_m=10)

    assert medidas.superficie_ha == pytest.approx(87.64, abs=0.05)
    assert medidas.perimetro_m == pytest.approx(3945, abs=2)
    assert medidas.centroide_lat == pytest.approx(-32.5262, abs=1e-4)
    assert medidas.centroide_lon == pytest.approx(-63.4042, abs=1e-4)
    assert medidas.superficie_interior_ha == pytest.approx(83.73, abs=0.05)
    # El interior siempre es menor: el buffer negativo saca la franja del borde.
    assert medidas.superficie_interior_ha < medidas.superficie_ha
