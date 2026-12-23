"""Tests unitarios del contorno de las zonas y su NDVI medio (HU-11). Matrices fijas, sin Earth Engine.

Los vértices son (fila, columna) de esquinas de píxel: el píxel (0, 0) va de (0, 0) a (1, 1).
"""

import numpy as np
import pytest

from satag.anomalias import Zona, agrupar_en_zonas
from satag.ndvi import Ventana
from satag.poligonos import a_coordenadas_utm, anillos_de_zona, area_con_signo, medir_zonas, ndvi_medio


def mascara(*filas):
    return np.array([[letra == "#" for letra in fila] for fila in filas])


def sin_repetir(anillo):
    """El anillo está cerrado y no pasa dos veces por el mismo vértice."""
    return anillo[0] == anillo[-1] and len(set(anillo)) == len(anillo) - 1


def test_ca1_un_pixel_es_un_cuadrado_antihorario_y_cerrado():
    (anillo,) = anillos_de_zona(mascara("...", ".#.", "..."))

    # Desde la esquina suroeste: sureste, noreste, noroeste y vuelta.
    assert anillo == [(2, 1), (2, 2), (1, 2), (1, 1), (2, 1)]
    assert area_con_signo(anillo) == 1


def test_ca1_los_tramos_rectos_no_tienen_vertices_intermedios():
    (anillo,) = anillos_de_zona(mascara("####", "####"))

    assert set(anillo) == {(0, 0), (0, 4), (2, 0), (2, 4)}
    assert len(anillo) == 5


def test_ca1_una_forma_en_l_tiene_seis_esquinas():
    (anillo,) = anillos_de_zona(mascara("#.", "##"))

    assert set(anillo) == {(0, 0), (0, 1), (1, 1), (1, 2), (2, 2), (2, 0)}
    assert sin_repetir(anillo)


def test_ca1_un_hueco_es_un_segundo_anillo_horario():
    exterior, hueco = anillos_de_zona(mascara("###", "#.#", "###"))

    assert area_con_signo(exterior) == 9
    assert area_con_signo(hueco) == -1
    assert set(hueco) == {(1, 1), (1, 2), (2, 1), (2, 2)}


@pytest.mark.parametrize(
    "filas, areas",
    [
        # El hueco toca el exterior en una esquina: tiene que ser un anillo aparte.
        pytest.param(("###", "#.#", "##."), [8, -1], id="hueco-toca-el-borde"),
        # Dos huecos que se tocan en una esquina: dos anillos, no uno en forma de ocho.
        pytest.param(("####", "#.##", "##.#", "####"), [16, -1, -1], id="huecos-que-se-tocan"),
    ],
)
def test_ca1_las_esquinas_compartidas_no_generan_anillos_que_se_tocan_a_si_mismos(filas, areas):
    anillos = anillos_de_zona(mascara(*filas))

    assert [area_con_signo(a) for a in anillos] == areas
    assert all(sin_repetir(a) for a in anillos)


def test_ca1_en_formas_irregulares_el_area_del_poligono_es_la_cantidad_de_pixeles():
    marcados = np.random.default_rng(seed=7).random((40, 40)) < 0.62  # semilla fija: siempre la misma matriz
    zonas = agrupar_en_zonas(marcados, minimo_pixeles=1)
    assert any(len(anillos_de_zona(z.pixeles)) > 5 for z in zonas)  # hay zonas con varios huecos

    for zona in zonas:
        anillos = anillos_de_zona(zona.pixeles)
        areas = [area_con_signo(a) for a in anillos]
        assert sum(areas) == zona.cantidad_pixeles
        assert areas[0] > 0 and all(a < 0 for a in areas[1:])  # un solo exterior, primero
        assert all(sin_repetir(a) for a in anillos)


def test_ca1_los_vertices_pasan_a_metros_utm():
    ventana = Ventana("EPSG:32720", (10, 0, 461480, 0, -10, 6401720), ancho=112, alto=110)

    # 3 columnas al este son +30 m en x; 2 filas al sur son -20 m en y.
    assert a_coordenadas_utm([(0, 0), (2, 3)], ventana) == [[461480, 6401720], [461510, 6401700]]


def test_ca1_ndvi_medio_solo_de_los_pixeles_de_la_zona():
    valores = np.array([[0.1, 0.2, 0.9, np.nan]], dtype=np.float32)

    assert ndvi_medio(Zona(mascara("##..")), valores) == pytest.approx(0.15)


def test_sin_zonas_no_se_consulta_earth_engine():
    # Sin Earth Engine inicializado, cualquier consulta fallaría.
    assert medir_zonas({"baja": [], "alta": []}, ndvi=None) == []
