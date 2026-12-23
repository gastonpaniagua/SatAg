"""Tests unitarios de la diferencia de NDVI entre dos fechas (HU-14). Matrices fijas, sin Earth Engine."""

from datetime import datetime, timezone

import numpy as np
import pytest

from satag.diferencia import FechasNoComparablesError, calcular_diferencia
from satag.estadisticas import calcular_estadisticas
from satag.ndvi import NdviLote, Ventana

NAN = np.nan


def ndvi(dia, valores, dentro=None, x0=461480.0, crs="EPSG:32720"):
    valores = np.array([valores], dtype=np.float32)
    alto, ancho = valores.shape
    return NdviLote(
        valores=valores,
        dentro=np.ones(valores.shape, dtype=bool) if dentro is None else np.array([dentro], dtype=bool),
        ventana=Ventana(crs, (10.0, 0, x0, 0, -10.0, 6401720.0), ancho=ancho, alto=alto),
        id_imagen=f"IMG_{dia:02}",
        adquirida_utc=datetime(2026, 9, dia, 14, 21, tzinfo=timezone.utc),
    )


def test_ca1_es_la_fecha_final_menos_la_inicial():
    d = calcular_diferencia(ndvi(2, [0.8, 0.2, 0.5]), ndvi(22, [0.3, 0.6, 0.5]))

    # Bajó 0,5; subió 0,4; no cambió.
    assert d.valores[0] == pytest.approx([-0.5, 0.4, 0.0], abs=1e-6)
    assert (d.inicial.id_imagen, d.final.id_imagen) == ("IMG_02", "IMG_22")


def test_ca1_solo_hay_dato_donde_lo_tienen_las_dos_fechas():
    d = calcular_diferencia(ndvi(2, [0.8, NAN, 0.5, NAN]), ndvi(22, [0.3, 0.6, NAN, NAN]))

    assert np.isnan(d.valores[0]).tolist() == [False, True, True, True]


def test_la_superficie_comparable_se_cuenta_sobre_todo_el_lote():
    # 4 píxeles del lote y 1 de afuera. Cada fecha ve 3 de 4, pero solo 2 coinciden.
    dentro = [1, 1, 1, 1, 0]
    d = calcular_diferencia(
        ndvi(2, [0.8, NAN, 0.5, 0.5, NAN], dentro), ndvi(22, [0.3, 0.6, NAN, 0.4, NAN], dentro)
    )

    e = calcular_estadisticas(d.valores, d.dentro)

    assert (e.pixeles_total, e.pixeles_validos) == (4, 2)
    assert e.media == pytest.approx(-0.3)  # (-0,5 - 0,1) / 2


@pytest.mark.parametrize("dia_final", [2, 1], ids=["misma-fecha", "orden-inverso"])
def test_rechaza_fechas_que_no_estan_en_orden(dia_final):
    with pytest.raises(FechasNoComparablesError, match="anterior"):
        calcular_diferencia(ndvi(2, [0.8]), ndvi(dia_final, [0.3]))


@pytest.mark.parametrize("cambio", [{"x0": 461490.0}, {"crs": "EPSG:32721"}], ids=["corrida-un-pixel", "otra-zona-utm"])
def test_rechaza_grillas_distintas_aunque_tengan_la_misma_forma(cambio):
    with pytest.raises(FechasNoComparablesError, match="grillas distintas"):
        calcular_diferencia(ndvi(2, [0.8, 0.1]), ndvi(22, [0.3, 0.2], **cambio))
