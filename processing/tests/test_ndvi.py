"""Tests unitarios del NDVI (HU-04: CA3 y CA4). No usan Earth Engine."""

import numpy as np

from satag.ndvi import aplicar_validez, ventana_para_caja
from satag.sentinel2 import Grilla

# Grilla nativa real del tile 20HMK (verificada en el Paso 14).
GRILLA_20HMK = Grilla(crs="EPSG:32720", transform=(10, 0, 399960, 0, -10, 6500020))


# --- CA4: ventana alineada a la grilla nativa de 10 m ----------------------------------

def test_ca4_ventana_del_lote_real_alineada_a_la_grilla_nativa():
    # Caja real del interior del lote de Arroyo Cabral, en metros UTM 20 Sur.
    caja = (461488.1488, 6400627.2536, 462590.4611, 6401711.0317)

    ventana = ventana_para_caja(caja, GRILLA_20HMK)

    assert ventana.crs == "EPSG:32720"
    assert ventana.transform == (10, 0, 461480, 0, -10, 6401720)
    assert (ventana.ancho, ventana.alto) == (112, 110)


def test_ca4_la_ventana_cubre_toda_la_caja():
    caja = (461488.1488, 6400627.2536, 462590.4611, 6401711.0317)
    v = ventana_para_caja(caja, GRILLA_20HMK)

    x_izq, y_sup = v.transform[2], v.transform[5]
    x_der, y_inf = x_izq + v.ancho * 10, y_sup - v.alto * 10
    assert x_izq <= caja[0] and x_der >= caja[2]
    assert y_inf <= caja[1] and y_sup >= caja[3]


def test_ca4_una_caja_justo_sobre_bordes_de_pixel_no_agrega_pixeles_de_mas():
    caja = (400000.0, 6499900.0, 400050.0, 6500000.0)  # 50 m x 100 m, bordes múltiplos de 10

    ventana = ventana_para_caja(caja, GRILLA_20HMK)

    assert (ventana.ancho, ventana.alto) == (5, 10)
    assert ventana.transform == (10, 0, 400000, 0, -10, 6500000)


# --- CA3: sin datos = NaN, nunca cero ----------------------------------------------------

def test_ca3_los_pixeles_no_validos_quedan_nan_y_un_cero_valido_sigue_siendo_cero():
    ndvi = np.array([[0.5, 0.2], [0.0, -0.1]], dtype=np.float32)
    valido = np.array([[1, 0], [1, 1]], dtype=np.uint8)

    resultado = aplicar_validez(ndvi, valido)

    assert resultado[0, 0] == np.float32(0.5)
    assert np.isnan(resultado[0, 1])
    assert resultado[1, 0] == 0.0  # NDVI 0 válido: no se confunde con "sin datos"
    assert resultado[1, 1] == np.float32(-0.1)
    assert resultado.dtype == np.float32
