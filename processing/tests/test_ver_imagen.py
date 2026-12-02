"""Tests unitarios de la imagen en color real (HU-03: CA1, CA3 y CA5). No usan Earth Engine.

Lo visual (que el borde coincida con el lote, CA2) se valida en el caso manual CP-HU03-01.
"""

from datetime import date
from pathlib import Path

from satag.ver_imagen import BANDAS_RGB, VIS_RGB, leer_argumentos, nombre_archivo


# --- CA1: color real con las bandas rojo, verde y azul ---------------------------------

def test_ca1_usa_las_bandas_rojo_verde_azul_en_ese_orden():
    # Sentinel-2: B4 = rojo, B3 = verde, B2 = azul. El orden importa: es R, G, B.
    assert BANDAS_RGB == ["B4", "B3", "B2"]
    assert VIS_RGB["bands"] == BANDAS_RGB


# --- CA3: margen configurable, 300 m por defecto ---------------------------------------

def test_ca3_margen_por_defecto_300_m_y_lado_800_px():
    args = leer_argumentos(["lote.geojson", "--fecha", "2026-11-09"])

    assert args.lote == Path("lote.geojson")
    assert args.fecha == date(2026, 11, 9)
    assert args.margen == 300
    assert args.lado == 800


def test_ca3_el_margen_y_el_lado_se_pueden_cambiar():
    args = leer_argumentos(["lote.geojson", "--fecha", "2026-11-09", "--margen", "50", "--lado", "400"])

    assert (args.margen, args.lado) == (50, 400)


# --- CA5: nombre del archivo ------------------------------------------------------------

def test_ca5_nombre_del_png_es_lote_fecha_rgb():
    assert nombre_archivo("arroyo-cabral-01", date(2026, 11, 9)) == "arroyo-cabral-01_2026-11-09_rgb.png"


# --- HU-07 CA4: imagen con la máscara resaltada --------------------------------------------

def test_hu07_nombre_del_png_con_mascara_resaltada():
    assert nombre_archivo("lote", date(2026, 9, 10), "cloud-score") == "lote_2026-09-10_rgb_cloud-score.png"
    assert nombre_archivo("lote", date(2026, 9, 10), "scl") == "lote_2026-09-10_rgb_scl.png"


def test_hu07_la_mascara_es_opcional_y_solo_acepta_cloud_score_o_scl():
    import pytest

    assert leer_argumentos(["l.geojson", "--fecha", "2026-09-10"]).mascara is None
    assert leer_argumentos(["l.geojson", "--fecha", "2026-09-10", "--mascara", "scl"]).mascara == "scl"
    with pytest.raises(SystemExit):
        leer_argumentos(["l.geojson", "--fecha", "2026-09-10", "--mascara", "otra"])
