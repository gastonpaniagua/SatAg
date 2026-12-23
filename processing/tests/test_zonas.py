"""Tests unitarios de la agrupación en zonas y el tamaño mínimo (HU-12). Matrices fijas, sin Earth Engine."""

import numpy as np
import pytest

from satag.anomalias import MINIMO_ZONA_PIXELES, agrupar_en_zonas


def mascara(*filas):
    """Dibuja la matriz con texto: '#' es un píxel anómalo."""
    return np.array([[letra == "#" for letra in fila] for fila in filas])


def dibujar(zona):
    return ["".join("#" if p else "." for p in fila) for fila in zona.pixeles]


def test_separa_grupos_que_no_se_tocan_y_los_ordena_de_mayor_a_menor():
    zonas = agrupar_en_zonas(mascara("#..##", "...##"), minimo_pixeles=1)

    assert [z.cantidad_pixeles for z in zonas] == [4, 1]
    assert dibujar(zonas[0]) == ["...##", "...##"]
    assert dibujar(zonas[1]) == ["#....", "....."]


@pytest.mark.parametrize(
    "filas",
    [
        pytest.param(("#.#", "###", "#.#"), id="hacia-arriba-y-abajo"),
        pytest.param(("###", "..#", "###"), id="vuelve-a-la-izquierda"),
        pytest.param(("..#", "..#", "###", "#..", "#.."), id="escalera"),
    ],
)
def test_una_forma_con_vueltas_es_una_sola_zona(filas):
    zonas = agrupar_en_zonas(mascara(*filas), minimo_pixeles=1)

    assert len(zonas) == 1
    assert dibujar(zonas[0]) == list(filas)


def test_dos_pixeles_unidos_solo_por_la_esquina_son_zonas_distintas():
    zonas = agrupar_en_zonas(mascara("#.", ".#"), minimo_pixeles=1)

    assert [z.cantidad_pixeles for z in zonas] == [1, 1]


def test_los_bordes_opuestos_de_la_matriz_no_se_tocan():
    # En NumPy el índice -1 es el último: sin control de bordes, los extremos se unirían.
    zonas = agrupar_en_zonas(mascara("#.#", "...", "#.#"), minimo_pixeles=1)

    assert len(zonas) == 4


def test_ca1_descarta_las_zonas_menores_al_minimo_y_conserva_la_justa():
    marcados = mascara("###.##.#")  # zonas de 3, 2 y 1 píxeles

    assert [z.cantidad_pixeles for z in agrupar_en_zonas(marcados, minimo_pixeles=2)] == [3, 2]
    assert [z.cantidad_pixeles for z in agrupar_en_zonas(marcados, minimo_pixeles=3)] == [3]


def test_ca1_el_minimo_por_defecto_es_20_pixeles_o_0_20_ha():
    assert MINIMO_ZONA_PIXELES == 20
    marcados = mascara("#" * 20 + "." + "#" * 19)

    assert [z.cantidad_pixeles for z in agrupar_en_zonas(marcados)] == [20]


def test_sin_pixeles_anomalos_no_hay_zonas():
    assert agrupar_en_zonas(mascara("...", "..."), minimo_pixeles=1) == []


def test_no_modifica_la_matriz_recibida():
    marcados = mascara("##.")
    agrupar_en_zonas(marcados, minimo_pixeles=1)
    assert marcados.tolist() == [[True, True, False]]


def test_rechaza_un_minimo_menor_que_uno():
    with pytest.raises(ValueError, match="mínimo"):
        agrupar_en_zonas(mascara("#"), minimo_pixeles=0)
