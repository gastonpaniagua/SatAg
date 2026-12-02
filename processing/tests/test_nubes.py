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
