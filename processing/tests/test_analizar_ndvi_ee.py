"""Test de integración del análisis completo (Etapa 2) contra Earth Engine, escribiendo en tmp_path."""

import json
from datetime import date

import pytest

from conftest import CARPETA_DATA
from satag.analisis import SuperficieInsuficienteError
from satag.analizar_ndvi import analizar, rutas_de_salida
from satag.sentinel2 import SinImagenError

pytestmark = pytest.mark.ee

FIRMA_PNG = b"\x89PNG\r\n\x1a\n"


def test_analisis_completo_del_lote_real_genera_los_cuatro_archivos(earth_engine, tmp_path):
    fecha = date(2026, 11, 9)

    resumen = analizar(CARPETA_DATA / "lote-arroyo-cabral-01.geojson", fecha, tmp_path)

    rutas = rutas_de_salida(tmp_path, "arroyo-cabral-01", fecha)
    assert rutas.mapa.read_bytes().startswith(FIRMA_PNG)
    assert rutas.overlay.read_bytes().startswith(FIRMA_PNG)
    limites = json.loads(rutas.limites.read_text(encoding="utf-8"))
    assert limites["desvio_max_m"] < 5
    assert "20261109T140751_20261109T142026_T20HMK" in resumen
    assert "válidos: 8361 (100.0 %)" in resumen

    # Etapa 4: las dos zonas altas junto al casco, iguales en la consola y en el GeoJSON.
    assert "Zonas anómalas: 2 " in resumen
    geojson = json.loads(rutas.zonas.read_text(encoding="utf-8"))
    propiedades = [f["properties"] for f in geojson["features"]]
    assert [(p["numero"], p["tipo"], p["superficie_ha"]) for p in propiedades] == [(1, "alta", 0.74), (2, "alta", 0.38)]
    assert geojson["id_imagen"] == "20261109T140751_20261109T142026_T20HMK"
    assert "no diagnostica" in geojson["aviso"]


def test_fecha_sin_imagen_no_genera_archivos(earth_engine, tmp_path):
    with pytest.raises(SinImagenError):
        analizar(CARPETA_DATA / "lote-arroyo-cabral-01.geojson", date(2026, 11, 10), tmp_path)
    assert list(tmp_path.iterdir()) == []


# --- HU-09: imágenes con poca superficie válida (medido el 2026-12-01) ----------------------

@pytest.mark.parametrize(
    "fecha, porcentaje",
    [
        pytest.param(date(2026, 10, 12), r"0\.0", id="lote-totalmente-tapado"),
        pytest.param(date(2026, 9, 10), r"51\.8", id="lote-tapado-a-medias"),
    ],
)
def test_hu09_imagen_con_poca_superficie_valida_no_genera_archivos(earth_engine, tmp_path, fecha, porcentaje):
    with pytest.raises(SuperficieInsuficienteError, match=porcentaje):
        analizar(CARPETA_DATA / "lote-arroyo-cabral-01.geojson", fecha, tmp_path)
    assert list(tmp_path.iterdir()) == []


def test_hu09_imagen_por_encima_del_minimo_se_analiza_sin_contar_lo_nublado(earth_engine, tmp_path):
    resumen = analizar(CARPETA_DATA / "lote-arroyo-cabral-01.geojson", date(2026, 10, 5), tmp_path)
    assert "válidos: 7421 (88.8 %)" in resumen
    assert len(list(tmp_path.iterdir())) == 4
