"""Tests unitarios del comando ver_serie y su gráfico (HU-13). Datos fijos, sin Earth Engine."""

import csv
from datetime import date, datetime, timezone
from pathlib import Path

import pytest
from matplotlib.dates import date2num
from matplotlib.figure import Figure

from satag.grafico import dibujar_serie, guardar_grafico
from satag.serie import PuntoSerie
from satag.ver_serie import formatear_serie, guardar_csv, leer_argumentos

DESDE, HASTA = date(2026, 9, 1), date(2026, 9, 30)


def punto(dia, ndvi, validos=1000, cloud_score=True):
    adquirida = datetime(2026, 9, dia, 14, 21, 26, tzinfo=timezone.utc)
    return PuntoSerie(f"IMG_{dia:02}", adquirida, cloud_score, 1000, validos, ndvi)


UTIL_1, PARCIAL, TAPADA, UTIL_2 = punto(2, 0.841), punto(10, 0.527, 518), punto(20, None, 0), punto(22, 0.274, 900)
SERIE = [UTIL_1, PARCIAL, TAPADA, UTIL_2]


def dibujar(utiles, descartadas=()):
    ejes = Figure().add_subplot()
    dibujar_serie(ejes, utiles, descartadas, DESDE, HASTA)
    return ejes


# --- Consola ------------------------------------------------------------------------------

def test_ca1_la_tabla_solo_muestra_las_imagenes_utiles():
    texto = formatear_serie("Lote X", DESDE, HASTA, SERIE)

    assert "4 imágenes  |  útiles: 2 (al menos 80 % del lote" in texto
    assert "2026-09-02 14:21       0.841        100.0  IMG_02" in texto
    assert "2026-09-22 14:21       0.274         90.0  IMG_22" in texto
    assert "IMG_10" not in texto and "IMG_20" not in texto


def test_avisa_cuantas_imagenes_no_tienen_cloud_score():
    sin_mascara = punto(27, None, 0, cloud_score=False)

    assert "1 sin Cloud Score+ todavía" in formatear_serie("Lote X", DESDE, HASTA, [*SERIE, sin_mascara])
    assert "Cloud Score+" not in formatear_serie("Lote X", DESDE, HASTA, SERIE)


@pytest.mark.parametrize("serie", [[], [TAPADA]])
def test_sin_imagenes_utiles_lo_dice_y_no_muestra_la_tabla(serie):
    texto = formatear_serie("Lote X", DESDE, HASTA, serie)

    assert f"{len(serie)} imágenes  |  útiles: 0" in texto
    assert "NDVI medio" not in texto


# --- CSV ----------------------------------------------------------------------------------

def test_ca1_el_csv_trae_todas_las_imagenes_y_dice_cuales_se_usaron(tmp_path):
    ruta = tmp_path / "sub" / "serie.csv"

    guardar_csv(SERIE, ruta)

    with ruta.open(newline="", encoding="utf-8") as archivo:
        filas = list(csv.DictReader(archivo))
    assert [(f["id_imagen"], f["ndvi_medio"], f["utilizada"]) for f in filas] == [
        ("IMG_02", "0.8410", "si"),
        ("IMG_10", "0.5270", "no"),
        ("IMG_20", "", "no"),  # sin dato: vacío, no 0
        ("IMG_22", "0.2740", "si"),
    ]
    assert filas[1]["adquirida_utc"] == "2026-09-10T14:21:26+00:00"
    assert (filas[1]["porcentaje_valido"], filas[1]["pixeles_validos"], filas[1]["pixeles_total"]) == ("51.8", "518", "1000")


# --- Gráfico ------------------------------------------------------------------------------

def test_ca1_la_linea_une_solo_las_imagenes_utiles_en_su_fecha():
    linea, marcas = dibujar([UTIL_1, UTIL_2], [PARCIAL, TAPADA]).lines

    assert list(linea.get_ydata()) == [0.841, 0.274]
    assert list(linea.get_xdata()) == [UTIL_1.adquirida_utc, UTIL_2.adquirida_utc]
    assert list(marcas.get_xdata()) == [PARCIAL.adquirida_utc, TAPADA.adquirida_utc]
    assert marcas.get_linestyle() == "None"  # marcas sueltas: no son valores de NDVI


def test_la_escala_es_fija_y_el_eje_cubre_todo_el_rango_pedido():
    ejes = dibujar([UTIL_1, UTIL_2])

    assert ejes.get_ylim() == (0.0, 1.0)
    inicio, fin = datetime(2026, 9, 1, tzinfo=timezone.utc), datetime(2026, 10, 1, tzinfo=timezone.utc)
    assert ejes.get_xlim() == (date2num(inicio), date2num(fin))  # el último día entra completo


def test_se_rotulan_primero_maximo_minimo_y_ultimo_sin_repetir():
    ejes = dibujar([punto(2, 0.5), punto(5, 0.9), punto(8, 0.6), punto(12, 0.1), punto(15, 0.3)])
    assert [t.get_text() for t in ejes.texts] == ["0.50", "0.90", "0.10", "0.30"]

    assert [t.get_text() for t in dibujar([UTIL_1]).texts] == ["0.84"]


def test_el_grafico_se_guarda_como_png(tmp_path):
    ruta = tmp_path / "sub" / "serie.png"
    guardar_grafico([UTIL_1, UTIL_2], [TAPADA], DESDE, HASTA, "Lote X", ruta)
    assert ruta.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")


def test_argumentos():
    args = leer_argumentos(["lote.geojson", "--desde", "2026-09-01", "--hasta", "2026-09-30"])
    assert (args.lote, args.desde, args.hasta) == (Path("lote.geojson"), DESDE, HASTA)
