"""Tests unitarios de la máscara de nubes (HU-07 CA1 y CA3). No usan Earth Engine."""

import pytest

from satag.nubes import (
    BANDA_CLOUD_SCORE,
    COLECCION_CLOUD_SCORE,
    UMBRAL_DESPEJADO,
    SinCloudScoreError,
    verificar_cloud_score,
)


def test_ca1_cloud_score_plus_banda_cs_cdf_umbral_dentro_del_rango_recomendado():
    assert COLECCION_CLOUD_SCORE == "GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED"
    assert BANDA_CLOUD_SCORE == "cs_cdf"
    assert UMBRAL_DESPEJADO == 0.60
    assert 0.50 <= UMBRAL_DESPEJADO <= 0.65  # rango que indica la documentación


def test_ca3_imagen_sin_cloud_score_no_se_analiza():
    with pytest.raises(SinCloudScoreError, match="ID_SIN_CS"):
        verificar_cloud_score("ID_SIN_CS", ["OTRO_ID"])


def test_ca3_imagen_con_cloud_score_sigue():
    verificar_cloud_score("ID_A", ["ID_B", "ID_A"])  # no lanza


# --- CA5: comparación con SCL ---------------------------------------------------------------

def test_ca5_clases_scl_de_nube_o_sombra_segun_el_catalogo():
    from satag.nubes import CLASES_SCL_NUBE_O_SOMBRA

    assert CLASES_SCL_NUBE_O_SOMBRA == (3, 8, 9, 10)  # sombra, nube media, nube alta, cirro


def test_ca5_comparacion_pixel_a_pixel_solo_dentro_del_lote():
    import numpy as np

    from satag.nubes import comparar_mascaras

    # 6 píxeles: los 5 primeros dentro del lote, el último fuera (no cuenta aunque difiera).
    dentro = np.array([[1, 1, 1, 1, 1, 0]])
    cloud_score = np.array([[1, 1, 0, 0, 1, 1]])
    scl = np.array([[1, 0, 0, 1, 1, 0]])

    c = comparar_mascaras(dentro, cloud_score, scl)

    assert c.pixeles_lote == 5
    assert (c.despejado_cloud_score, c.despejado_scl) == (3, 3)
    assert c.coinciden == 3  # posiciones 0, 2 y 4
    assert (c.solo_cloud_score, c.solo_scl) == (1, 1)  # posiciones 1 y 3
    assert c.porcentaje(c.coinciden) == 60.0


def test_ca5_comparacion_sin_pixeles_del_lote_no_divide_por_cero():
    import numpy as np

    from satag.nubes import comparar_mascaras

    c = comparar_mascaras(np.zeros((1, 2)), np.ones((1, 2)), np.ones((1, 2)))
    assert c.pixeles_lote == 0 and c.porcentaje(c.coinciden) == 0.0


def test_ca5_solo_cloud_score_y_solo_scl_no_se_confunden():
    import numpy as np

    from satag.nubes import comparar_mascaras

    # Como el 10/09: Cloud Score+ ve despejado donde SCL marca nube, nunca al revés.
    c = comparar_mascaras(np.ones((1, 3)), np.array([[1, 1, 1]]), np.array([[0, 0, 1]]))

    assert (c.solo_cloud_score, c.solo_scl) == (2, 0)
