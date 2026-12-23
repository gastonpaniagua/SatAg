"""Tests unitarios de la detección de anomalías (HU-10: CA1 y CA2). Matrices fijas, sin Earth Engine."""

import numpy as np
import pytest

from satag.anomalias import UMBRAL_ANOMALIA, detectar_anomalias

NAN = np.nan


def matriz(*filas):
    return np.array(filas, dtype=np.float32)


def todo_dentro(valores):
    return np.ones(valores.shape, dtype=bool)


def test_ca1_el_umbral_es_0_10_de_ndvi():
    assert UMBRAL_ANOMALIA == 0.10


def test_ca1_usa_ese_umbral_si_no_se_indica_otro():
    valores = matriz([0.50, 0.50, 0.50, 0.42, 0.38])  # diferencias: 0,08 (normal) y 0,12 (anómala)

    a = detectar_anomalias(valores, todo_dentro(valores))

    assert a.umbral == 0.10
    assert a.baja.tolist() == [[False, False, False, False, True]]


def test_ca2_distingue_ndvi_bajo_de_ndvi_alto():
    valores = matriz([0.5, 0.5, 0.5], [0.2, 0.5, 0.9])

    a = detectar_anomalias(valores, todo_dentro(valores))

    assert a.mediana == pytest.approx(0.5)
    assert a.baja.tolist() == [[False, False, False], [True, False, False]]
    assert a.alta.tolist() == [[False, False, False], [False, False, True]]


def test_ca1_la_referencia_es_la_mediana_no_la_media():
    # Mediana 0,2; media 0,44. Contra la media, los píxeles de 0,2 darían "bajos" (0,24 de diferencia).
    valores = matriz([0.2, 0.2, 0.2, 0.8, 0.8])

    a = detectar_anomalias(valores, todo_dentro(valores))

    assert a.mediana == pytest.approx(0.2)
    assert not a.baja.any()
    assert a.alta.tolist() == [[False, False, False, True, True]]


def test_ca1_una_diferencia_igual_al_umbral_no_es_anomala():
    # 0,25 - 0,5 - 0,75 se representan sin error en binario: el límite es exacto.
    valores = matriz([0.25, 0.5, 0.75])

    a = detectar_anomalias(valores, todo_dentro(valores), umbral=0.25)

    assert not a.baja.any() and not a.alta.any()


def test_lo_de_fuera_del_lote_no_se_marca_ni_mueve_la_mediana():
    valores = matriz([0.2, 0.2, 0.9, 0.9, 0.9, 0.9, 0.0])  # afuera hay valores altos y uno bajo
    dentro = np.array([[1, 1, 0, 0, 0, 0, 0]], dtype=bool)

    a = detectar_anomalias(valores, dentro)

    assert a.mediana == pytest.approx(0.2)
    assert not a.baja.any() and not a.alta.any()


def test_los_pixeles_sin_dato_no_se_marcan_ni_rompen_la_mediana():
    valores = matriz([0.5, 0.5, NAN, 0.1])

    a = detectar_anomalias(valores, todo_dentro(valores))

    assert a.mediana == pytest.approx(0.5)
    assert a.baja.tolist() == [[False, False, False, True]]
    assert not a.alta.any()


def test_lote_sin_pixeles_validos_no_tiene_anomalias():
    valores = matriz([NAN, NAN])

    a = detectar_anomalias(valores, todo_dentro(valores))

    assert a.mediana is None
    assert a.baja.shape == a.alta.shape == (1, 2)
    assert not a.baja.any() and not a.alta.any()


@pytest.mark.parametrize("umbral", [0, -0.1])
def test_rechaza_un_umbral_que_no_es_positivo(umbral):
    valores = matriz([0.5])
    with pytest.raises(ValueError, match="umbral"):
        detectar_anomalias(valores, todo_dentro(valores), umbral=umbral)
