"""Tests unitarios de la búsqueda de imágenes (HU-02, CA2 a CA6). No usan Earth Engine.

La fixture imagenes_2026-09-01_a_2026-09-10.json es la respuesta real de Earth Engine
para el lote de Arroyo Cabral en ese rango, guardada el 2026-11-30.
"""

import json
from datetime import date, datetime, timezone

import pytest

from conftest import CARPETA_FIXTURES
from satag.buscar_imagenes import (
    NOTA_DESPEJADO,
    NOTA_NUBOSIDAD,
    FilaImagen,
    RangoInvalidoError,
    armar_filas,
    formatear_reporte,
    resolver_rango,
)
from satag.sentinel2 import fin_exclusivo

HOY = date(2026, 11, 30)  # fecha de referencia fija: los tests no leen el reloj


def datos_septiembre() -> dict:
    ruta = CARPETA_FIXTURES / "imagenes_2026-09-01_a_2026-09-10.json"
    return json.loads(ruta.read_text(encoding="utf-8"))


def sin_imagenes() -> dict:
    return {"id": [], "fecha_ms": [], "nubes_pct": [], "tile": [], "satelite": [], "despejado_pct": []}


# --- CA2: rango de fechas inclusivo, por defecto 90 días -------------------------------

def test_ca2_sin_fechas_usa_los_ultimos_90_dias_desde_la_referencia():
    assert resolver_rango(None, None, HOY) == (date(2026, 9, 1), HOY)


def test_ca2_con_solo_hasta_cuenta_90_dias_hacia_atras_desde_hasta():
    assert resolver_rango(None, date(2026, 3, 31), HOY) == (date(2025, 12, 31), date(2026, 3, 31))


def test_ca2_respeta_las_fechas_indicadas():
    assert resolver_rango(date(2026, 9, 1), date(2026, 9, 30), HOY) == (date(2026, 9, 1), date(2026, 9, 30))


def test_ca2_un_solo_dia_es_un_rango_valido():
    assert resolver_rango(date(2026, 11, 10), date(2026, 11, 10), HOY) == (date(2026, 11, 10), date(2026, 11, 10))


def test_ca2_la_fecha_final_es_inclusiva_en_el_filtro_de_earth_engine():
    # filterDate excluye el final: para incluir el 30/09 hay que pedir hasta el 01/10.
    assert fin_exclusivo(date(2026, 9, 30)) == date(2026, 10, 1)


# --- CA3: datos de cada imagen, con fecha y hora en UTC --------------------------------

def test_ca3_arma_una_fila_por_imagen_con_fecha_utc():
    filas = armar_filas(datos_septiembre())

    assert len(filas) == 3
    assert filas[0] == FilaImagen(
        adquirida_utc=datetime(2026, 9, 2, 14, 21, 54, 62000, tzinfo=timezone.utc),
        satelite="Sentinel-2A",
        tile="20HMK",
        nubes_escena_pct=0.003915,
        id="20260902T141101_20260902T141321_T20HMK",
        despejado_lote_pct=100.0,
    )
    assert [f.adquirida_utc.date() for f in filas] == [date(2026, 9, 2), date(2026, 9, 5), date(2026, 9, 10)]


def test_ca3_el_reporte_muestra_fecha_satelite_tile_nubosidad_e_id():
    filas = armar_filas(datos_septiembre())
    reporte = formatear_reporte("Lote X", date(2026, 9, 1), date(2026, 9, 10), filas)

    assert "2026-09-05 14:21 Sentinel-2B  20HMK          76.3          0.0  20260905T140709_20260905T142031_T20HMK" in reporte
    assert "2026-09-01 a 2026-09-10 (UTC)  |  3 imágenes" in reporte


def test_ca3_listas_de_distinto_largo_son_un_error():
    datos = datos_septiembre()
    datos["tile"].pop()
    with pytest.raises(ValueError):
        armar_filas(datos)


# --- CA4: desde posterior a hasta -------------------------------------------------------

def test_ca4_rechaza_desde_posterior_a_hasta():
    with pytest.raises(RangoInvalidoError, match="no puede ser posterior"):
        resolver_rango(date(2026, 10, 1), date(2026, 9, 1), HOY)


# --- CA5: sin imágenes no es un error ---------------------------------------------------

def test_ca5_sin_imagenes_informa_cero_sin_tabla():
    reporte = formatear_reporte("Lote X", date(2026, 11, 10), date(2026, 11, 10), armar_filas(sin_imagenes()))

    assert "0 imágenes" in reporte
    assert "Fecha (UTC)" not in reporte


# --- CA6: aclaración de la nubosidad ----------------------------------------------------

def test_ca6_el_reporte_aclara_que_la_nubosidad_es_de_la_escena():
    reporte = formatear_reporte("Lote X", date(2026, 9, 1), date(2026, 9, 10), armar_filas(datos_septiembre()))
    assert NOTA_NUBOSIDAD in reporte
    assert "no la del lote" in NOTA_NUBOSIDAD


# --- HU-08: porcentaje del lote despejado por imagen ---------------------------------------

def test_hu08_ca1_cada_fila_trae_el_porcentaje_del_lote_despejado():
    filas = armar_filas(datos_septiembre())
    assert [f.despejado_lote_pct for f in filas] == pytest.approx([100.0, 0.0, 51.809], abs=0.001)


def test_hu08_ca1_el_reporte_muestra_la_columna_y_explica_que_es():
    filas = armar_filas(datos_septiembre())
    reporte = formatear_reporte("Lote X", date(2026, 9, 1), date(2026, 9, 10), filas)

    assert "Nubes tile %" in reporte and "Lote desp. %" in reporte
    assert "51.8  20260910T140701_20260910T141854_T20HMK" in reporte
    assert NOTA_DESPEJADO in reporte and "Cloud Score+" in NOTA_DESPEJADO


def test_hu08_imagen_sin_cloud_score_se_muestra_como_nd():
    from satag.nubes import SIN_CLOUD_SCORE

    datos = datos_septiembre()
    datos["despejado_pct"][1] = SIN_CLOUD_SCORE

    filas = armar_filas(datos)
    reporte = formatear_reporte("Lote X", date(2026, 9, 1), date(2026, 9, 10), filas)

    assert filas[1].despejado_lote_pct is None
    assert "76.3          n/d  20260905T140709_20260905T142031_T20HMK" in reporte


def test_hu08_sin_el_dato_en_la_respuesta_las_filas_quedan_sin_porcentaje():
    datos = datos_septiembre()
    del datos["despejado_pct"]
    assert all(f.despejado_lote_pct is None for f in armar_filas(datos))
