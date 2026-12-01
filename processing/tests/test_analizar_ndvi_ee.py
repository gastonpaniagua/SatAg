"""Test de integración del análisis completo (Etapa 2) contra Earth Engine, escribiendo en tmp_path."""

import json
from datetime import date

import pytest

from conftest import CARPETA_DATA
from satag.analizar_ndvi import analizar, rutas_de_salida
from satag.sentinel2 import SinImagenError

pytestmark = pytest.mark.ee

FIRMA_PNG = b"\x89PNG\r\n\x1a\n"


def test_analisis_completo_del_lote_real_genera_los_tres_archivos(earth_engine, tmp_path):
    fecha = date(2026, 11, 9)

    resumen = analizar(CARPETA_DATA / "lote-arroyo-cabral-01.geojson", fecha, tmp_path)

    rutas = rutas_de_salida(tmp_path, "arroyo-cabral-01", fecha)
    assert rutas.mapa.read_bytes().startswith(FIRMA_PNG)
    assert rutas.overlay.read_bytes().startswith(FIRMA_PNG)
    limites = json.loads(rutas.limites.read_text(encoding="utf-8"))
    assert limites["desvio_max_m"] < 5
    assert "20261109T140751_20261109T142026_T20HMK" in resumen
    assert "válidos: 8361 (100.0 %)" in resumen


def test_fecha_sin_imagen_no_genera_archivos(earth_engine, tmp_path):
    with pytest.raises(SinImagenError):
        analizar(CARPETA_DATA / "lote-arroyo-cabral-01.geojson", date(2026, 11, 10), tmp_path)
    assert list(tmp_path.iterdir()) == []
