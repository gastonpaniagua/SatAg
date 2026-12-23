"""Tests de integración del comando ver_serie (HU-13) contra Earth Engine, escribiendo en tmp_path."""

from datetime import date

import pytest

from conftest import CARPETA_DATA
from satag.ver_serie import generar_serie

pytestmark = pytest.mark.ee

LOTE = CARPETA_DATA / "lote-arroyo-cabral-01.geojson"


def test_ca1_serie_real_genera_grafico_y_csv(earth_engine, tmp_path):
    texto = generar_serie(LOTE, date(2026, 9, 1), date(2026, 9, 30), tmp_path)

    assert "8 imágenes  |  útiles: 4 " in texto
    assert "no diagnostica" in texto
    base = "arroyo-cabral-01_2026-09-01_2026-09-30_serie"
    assert sorted(r.name for r in tmp_path.iterdir()) == [f"{base}.csv", f"{base}.png"]


def test_si_todas_estan_tapadas_solo_genera_el_csv(earth_engine, tmp_path):
    texto = generar_serie(LOTE, date(2026, 10, 10), date(2026, 10, 25), tmp_path)

    assert "útiles: 0 " in texto
    assert [r.suffix for r in tmp_path.iterdir()] == [".csv"]


def test_sin_imagenes_no_genera_archivos(earth_engine, tmp_path):
    texto = generar_serie(LOTE, date(2026, 11, 10), date(2026, 11, 10), tmp_path)

    assert "0 imágenes" in texto
    assert list(tmp_path.iterdir()) == []
