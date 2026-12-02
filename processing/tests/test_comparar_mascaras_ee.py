"""Tests de integración de HU-07 CA4 y CA5: Cloud Score+ contra SCL en fechas reales.

Medido el 2026-12-01 en el lote de Arroyo Cabral (% del lote despejado, CS+ / SCL):
09/11 = 100 / 100, 12/10 = 0 / 0, 10/09 = 51,8 / 0,01 (1 píxel), 15/10 = 0 / 40,6.
Validación visual: el 10/09 hay nubes sueltas (CS+ las marca, SCL marca todo) y el 15/10 el lote
está cubierto de nubes y sombras (SCL deja un 40 % como despejado por error).
"""

from datetime import date

import pytest

from conftest import CARPETA_DATA
from satag.comparar_mascaras import comparar_en_fecha
from satag.lotes import a_geometria_ee, leer_anillo
from satag.ver_imagen import generar_imagen_rgb

pytestmark = pytest.mark.ee


@pytest.fixture(scope="module")
def lote(earth_engine):
    _, anillo = leer_anillo(CARPETA_DATA / "lote-arroyo-cabral-01.geojson")
    return a_geometria_ee(anillo)


@pytest.mark.parametrize("fecha, despejado", [(date(2026, 11, 9), 100.0), (date(2026, 10, 12), 0.0)])
def test_ca5_en_fechas_claras_o_tapadas_los_dos_metodos_coinciden(lote, fecha, despejado):
    c = comparar_en_fecha(lote, fecha)
    assert c.porcentaje(c.despejado_cloud_score) == despejado
    assert c.porcentaje(c.despejado_scl) == despejado
    assert c.coinciden == c.pixeles_lote


def test_ca5_parcial_cloud_score_ve_medio_lote_y_scl_nada(lote):
    c = comparar_en_fecha(lote, date(2026, 9, 10))
    assert 40 < c.porcentaje(c.despejado_cloud_score) < 65
    assert c.porcentaje(c.despejado_scl) < 1  # SCL deja 1 píxel de 8361 (0,01 %)


def test_ca5_lote_tapado_que_scl_deja_pasar_en_parte(lote):
    c = comparar_en_fecha(lote, date(2026, 10, 15))
    assert c.despejado_cloud_score == 0
    assert c.porcentaje(c.despejado_scl) > 20


def test_ca5_un_umbral_mas_bajo_deja_mas_lote_despejado(lote):
    bajo = comparar_en_fecha(lote, date(2026, 9, 10), umbral=0.50)
    alto = comparar_en_fecha(lote, date(2026, 9, 10), umbral=0.65)
    assert bajo.despejado_cloud_score > alto.despejado_cloud_score


@pytest.mark.parametrize("mascara", ["cloud-score", "scl"])
def test_ca4_imagen_rgb_con_mascara_resaltada(lote, tmp_path, mascara):
    destino = tmp_path / f"{mascara}.png"
    generar_imagen_rgb(lote, date(2026, 9, 10), destino, lado_px=200, mascara=mascara)
    assert destino.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
