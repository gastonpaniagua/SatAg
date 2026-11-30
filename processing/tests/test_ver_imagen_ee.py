"""Tests de integración de HU-03 (CA1, CA4 y CA6) contra Earth Engine en vivo.

Cada test escribe en su propia carpeta temporal (tmp_path), no en processing/output.
"""

import struct
from datetime import date
from pathlib import Path

import pytest

from conftest import CARPETA_DATA
from satag.lotes import a_geometria_ee, leer_anillo
from satag.ver_imagen import SinImagenError, generar_imagen_rgb

pytestmark = pytest.mark.ee

FIRMA_PNG = b"\x89PNG\r\n\x1a\n"


@pytest.fixture
def lote_real():
    _, anillo = leer_anillo(CARPETA_DATA / "lote-arroyo-cabral-01.geojson")
    return a_geometria_ee(anillo)


def dimensiones_png(ruta: Path) -> tuple[int, int]:
    """Ancho y alto de un PNG: están en el bloque IHDR, en los bytes 16 a 24 del archivo."""
    return struct.unpack(">II", ruta.read_bytes()[16:24])


def test_ca1_ca6_genera_el_png_de_una_fecha_con_imagen_e_informa_su_id(earth_engine, lote_real, tmp_path):
    destino = tmp_path / "rgb.png"

    id_imagen = generar_imagen_rgb(lote_real, date(2026, 11, 9), destino, lado_px=400)

    assert id_imagen == "20261109T140751_20261109T142026_T20HMK"
    assert destino.read_bytes().startswith(FIRMA_PNG)
    assert max(dimensiones_png(destino)) == 400  # "dimensions" fija el lado mayor


def test_ca4_sin_imagen_esa_fecha_avisa_y_no_crea_archivo(earth_engine, lote_real, tmp_path):
    destino = tmp_path / "rgb.png"

    with pytest.raises(SinImagenError, match="2026-11-10"):
        generar_imagen_rgb(lote_real, date(2026, 11, 10), destino)

    assert not destino.exists()
