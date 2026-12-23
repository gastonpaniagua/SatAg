"""Tests de integración del comando comparar_fechas (HU-14) contra Earth Engine, escribiendo en tmp_path."""

from datetime import date

import pytest

from conftest import CARPETA_DATA
from satag.analizar_ndvi import SuperficieInsuficienteError
from satag.comparar_fechas import comparar

pytestmark = pytest.mark.ee

LOTE = CARPETA_DATA / "lote-arroyo-cabral-01.geojson"


def test_ca1_compara_dos_fechas_reales_y_genera_el_mapa(earth_engine, tmp_path):
    texto = comparar(LOTE, date(2026, 9, 2), date(2026, 9, 22), tmp_path)

    assert "NDVI medio: 0.841 → 0.274" in texto  # los mismos valores que la serie
    (mapa,) = tmp_path.iterdir()
    assert mapa.name == "arroyo-cabral-01_2026-09-02_2026-09-22_diferencia.png"


def test_ca1_no_compara_con_una_fecha_no_valida(earth_engine, tmp_path):
    with pytest.raises(SuperficieInsuficienteError, match="2026-09-10 tiene 51.8 %"):
        comparar(LOTE, date(2026, 9, 2), date(2026, 9, 10), tmp_path)
    assert list(tmp_path.iterdir()) == []
