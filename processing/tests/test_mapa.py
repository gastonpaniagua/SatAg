"""Tests unitarios del mapa NDVI (HU-06: CA1 a CA4). Sin Earth Engine: usan matrices fijas y tmp_path."""

import json
import struct

import matplotlib
import numpy as np
import pytest
from matplotlib.figure import Figure
from matplotlib.image import imread

from satag.mapa import (
    DIFERENCIA_MAX,
    NDVI_MAX,
    NDVI_MIN,
    PALETA,
    Contorno,
    LimitesGeo,
    colorear,
    colorear_diferencia,
    dibujar_contornos,
    envolvente_y_desvio,
    guardar_limites,
    guardar_mapa_diferencia,
    guardar_mapa_con_leyenda,
    guardar_overlay,
)

NAN = np.nan
FIRMA_PNG = b"\x89PNG\r\n\x1a\n"


def colores_ndvi(*valores):
    """Color de cada valor, con todos los píxeles dentro del lote."""
    matriz = np.array([valores], dtype=np.float32)
    return colorear(matriz, np.ones(matriz.shape, dtype=bool))[0]


def luminancia(rgba: np.ndarray) -> float:
    """Luminancia relativa aproximada (más alta = más claro)."""
    r, g, b = (rgba[:3] / 255.0)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


# --- CA2: escala fija y paleta secuencial -----------------------------------------------

def test_ca2_escala_fija_de_0_a_1_con_paleta_greens():
    assert (NDVI_MIN, NDVI_MAX, PALETA) == (0.0, 1.0, "Greens")


def test_ca2_el_mismo_valor_da_el_mismo_color_sin_importar_el_resto_de_la_imagen():
    # Escala fija: 0,5 se pinta igual en un lote pobre que en uno muy verde (no hay auto-estiramiento).
    assert (colores_ndvi(0.5, 0.1)[0] == colores_ndvi(0.5, 0.9)[0]).all()


def test_ca2_mas_ndvi_es_mas_oscuro_paleta_secuencial():
    colores = colores_ndvi(0.0, 0.25, 0.5, 0.75, 1.0)
    luminancias = [luminancia(c) for c in colores]
    assert luminancias == sorted(luminancias, reverse=True)


def test_ca2_valores_fuera_de_escala_toman_el_color_del_extremo():
    colores = colores_ndvi(-0.3, 0.0, 1.0, 1.4)
    assert (colores[0] == colores[1]).all()
    assert (colores[2] == colores[3]).all()


# --- CA3: sin dato = gris, fuera del lote = transparente --------------------------------

def test_ca3_sin_dato_gris_opaco_y_fuera_del_lote_transparente():
    valores = np.array([[NAN, 0.0, 0.4, NAN]], dtype=np.float32)
    colores = colorear(valores, np.array([[1, 1, 1, 0]], dtype=bool))[0]
    assert colores[0].tolist() == [140, 140, 140, 255]
    assert colores[1, 3] == 255 and colores[2, 3] == 255
    assert colores[3, 3] == 0
    # Un NDVI de 0 válido se pinta (no es "sin dato").
    assert (colores[1, :3] == np.array(matplotlib.colormaps["Greens"](0.0, bytes=True)[:3])).all()


def test_ca3_overlay_png_un_pixel_por_pixel_con_transparencia(tmp_path):
    valores = np.array([[NAN, 0.2, 0.8], [0.5, NAN, 0.1]], dtype=np.float32)
    ruta = tmp_path / "overlay.png"

    dentro = np.array([[0, 1, 1], [1, 1, 1]], dtype=bool)
    guardar_overlay(valores, dentro, ruta)

    leido = imread(ruta)  # valores 0..1, forma (alto, ancho, 4)
    assert leido.shape == (2, 3, 4)
    assert leido[0, 0, 3] == 0  # fuera del lote
    assert leido[1, 1].tolist() == pytest.approx([140 / 255] * 3 + [1])  # sin dato
    assert leido[0, 1, 3] == 1


# --- CA1: PNG con paleta y leyenda -------------------------------------------------------

def test_ca1_mapa_con_leyenda_es_un_png(tmp_path):
    valores = np.array([[NAN, 0.2], [0.6, 0.9]], dtype=np.float32)
    ruta = tmp_path / "sub" / "mapa.png"

    guardar_mapa_con_leyenda(valores, np.ones((2, 2), dtype=bool), ruta, "Lote X", "9/11/2026")

    contenido = ruta.read_bytes()
    assert contenido.startswith(FIRMA_PNG)
    ancho, alto = struct.unpack(">II", contenido[16:24])
    assert ancho > 300 and alto > 300  # figura completa, no 2 x 2 píxeles


@pytest.mark.parametrize("dentro_del_hueco, textos", [(True, ["Sin dato (nubes o sombras)"]), (False, [])])
def test_ca1_la_leyenda_explica_el_gris_solo_si_falta_algun_dato_del_lote(tmp_path, monkeypatch, dentro_del_hueco, textos):
    figuras = []
    monkeypatch.setattr(Figure, "savefig", lambda figura, *_, **__: figuras.append(figura))
    valores = np.array([[NAN, 0.2]], dtype=np.float32)

    guardar_mapa_con_leyenda(valores, np.array([[dentro_del_hueco, True]]), tmp_path / "mapa.png", "Lote X", "9/11/2026")

    assert [t.get_text() for leyenda in figuras[0].legends for t in leyenda.get_texts()] == textos


# --- HU-10: contorno de las zonas anómalas ----------------------------------------------

def dibujar(contornos):
    ejes = Figure().add_subplot()
    dibujar_contornos(ejes, contornos)
    return ejes


CUADRADO = [(2, 1), (2, 2), (1, 2), (1, 1), (2, 1)]  # borde del píxel (fila 1, columna 1)


def test_hu10_el_contorno_rodea_al_pixel_y_no_a_su_centro():
    rectangulo = [(2, 1), (2, 4), (1, 4), (1, 1), (2, 1)]  # fila 1, columnas 1 a 3

    (linea,) = dibujar([Contorno("baja", [rectangulo])]).lines

    # imshow dibuja la columna 1 entre 0,5 y 1,5, y la fila 1 igual.
    assert list(linea.get_xdata()) == [0.5, 3.5, 3.5, 0.5, 0.5]
    assert list(linea.get_ydata()) == [1.5, 1.5, 0.5, 0.5, 1.5]


def test_hu10_ca2_bajo_y_alto_se_distinguen_por_color_y_por_trazo_y_estan_en_la_leyenda():
    ejes = dibujar([Contorno("baja", [CUADRADO]), Contorno("alta", [CUADRADO])])

    baja, alta = ejes.lines
    assert baja.get_color() != alta.get_color()
    assert baja.get_linestyle() != alta.get_linestyle()
    assert [t.get_text() for t in ejes.get_legend().get_texts()] == ["NDVI bajo", "NDVI alto"]
    assert [t.get_text() for t in ejes.texts] == ["1", "2"]


def test_hu10_se_dibujan_los_huecos_y_la_leyenda_solo_tiene_lo_que_hay():
    ejes = dibujar([Contorno("alta", [CUADRADO, CUADRADO])])

    assert len(ejes.lines) == 2
    assert [t.get_text() for t in ejes.get_legend().get_texts()] == ["NDVI alto"]


def test_hu10_sin_zonas_el_mapa_no_cambia():
    ejes = dibujar([])
    assert not ejes.lines and not ejes.texts and ejes.get_legend() is None


# --- HU-14: mapa de diferencias --------------------------------------------------------

def color_diferencia(*valores):
    matriz = np.array([valores], dtype=np.float32)
    return colorear_diferencia(matriz, np.ones(matriz.shape, dtype=bool))[0].astype(int)


def test_hu14_escala_divergente_bajo_marron_subio_verde_azulado_y_sin_cambio_neutro():
    bajo, igual, subio = color_diferencia(-0.8, 0.0, 0.8)

    assert bajo[0] > bajo[2]  # más rojo que azul: marrón
    assert subio[2] > subio[0]  # más azul que rojo: verde azulado
    assert max(igual[:3]) - min(igual[:3]) <= 5  # sin tono
    assert luminancia(igual) > luminancia(bajo) and luminancia(igual) > luminancia(subio)


def test_hu14_la_escala_es_fija_y_lo_que_se_pasa_toma_el_color_del_extremo():
    assert DIFERENCIA_MAX == 0.8
    solo, acompanado = color_diferencia(0.2), color_diferencia(0.2, -0.7)
    assert solo[0].tolist() == acompanado[0].tolist()
    colores = color_diferencia(0.8, 1.5, -0.8, -1.5)
    assert colores[0].tolist() == colores[1].tolist() and colores[2].tolist() == colores[3].tolist()


def test_hu14_sin_dato_es_gris_opaco_y_fuera_del_lote_transparente():
    valores = np.array([[0.0, NAN, NAN]], dtype=np.float32)
    dentro = np.array([[1, 1, 0]], dtype=bool)

    sin_cambio, sin_dato, afuera = colorear_diferencia(valores, dentro)[0]

    assert sin_dato.tolist() == [140, 140, 140, 255]
    assert sin_dato.tolist() != sin_cambio.tolist()
    assert afuera[3] == 0


def test_hu14_el_mapa_de_diferencias_es_un_png(tmp_path):
    ruta = tmp_path / "sub" / "diferencia.png"
    valores = np.array([[0.1, NAN], [-0.4, 0.3]], dtype=np.float32)

    guardar_mapa_diferencia(valores, np.ones((2, 2), dtype=bool), ruta, "Lote X", "02/09 a 22/09")

    assert ruta.read_bytes().startswith(FIRMA_PNG)


# --- CA4: límites geográficos para imageOverlay -----------------------------------------

def test_ca4_rectangulo_perfecto_no_tiene_desvio_y_el_orden_no_importa():
    esquinas = [(-63.40, -32.52), (-63.39, -32.52), (-63.39, -32.53), (-63.40, -32.53)]
    desordenadas = [esquinas[2], esquinas[0], esquinas[3], esquinas[1]]

    for e in (esquinas, desordenadas):
        limites = envolvente_y_desvio(e)
        assert (limites.sur, limites.oeste, limites.norte, limites.este) == (-32.53, -63.40, -32.52, -63.39)
        assert limites.desvio_max_m == pytest.approx(0, abs=1e-6)


def test_ca4_una_esquina_corrida_0_0001_grados_de_longitud_son_unos_9_metros():
    # A -32,5° de latitud, 0,0001° de longitud son 111320 × cos(32,5°) × 0,0001 ≈ 9,39 m.
    esquinas = [(-63.40, -32.52), (-63.39, -32.52), (-63.39, -32.53), (-63.3999, -32.53)]
    assert envolvente_y_desvio(esquinas).desvio_max_m == pytest.approx(9.39, abs=0.01)


def test_ca4_limites_en_formato_leaflet(tmp_path):
    limites = LimitesGeo(sur=-32.53, oeste=-63.41, norte=-32.52, este=-63.39, desvio_max_m=4.2)
    ruta = tmp_path / "limites.json"

    guardar_limites(limites, ruta)

    datos = json.loads(ruta.read_text(encoding="utf-8"))
    assert datos["leaflet_bounds"] == [[-32.53, -63.41], [-32.52, -63.39]]  # [[sur, oeste], [norte, este]]
    assert datos["crs"] == "EPSG:4326"
    assert datos["desvio_max_m"] == 4.2
