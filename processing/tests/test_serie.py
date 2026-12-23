"""Tests unitarios de la serie temporal (HU-13). Datos fijos, sin Earth Engine."""

from datetime import datetime, timezone

import pytest

from satag.serie import PuntoSerie, armar_serie, puntos_utiles

DATOS = {
    "id": ["IMG_A", "IMG_B"],
    "fecha_ms": [1788358886000, 1788618086000],  # 2026-09-02 y 2026-09-05, 14:21:26 UTC
    "tiene_cloud_score": [True, True],
    "pixeles_total": [200, 200],
    "pixeles_validos": [150, 0],
    "suma_ndvi": [60.0, 0.0],
}


def punto(validos, ndvi=0.5, total=1000):
    return PuntoSerie("IMG", datetime(2026, 9, 2, tzinfo=timezone.utc), True, total, validos, ndvi)


def test_ca1_el_ndvi_medio_se_divide_por_los_pixeles_validos_no_por_el_total():
    primero, _ = armar_serie(DATOS)

    assert primero.ndvi_medio == pytest.approx(0.4)  # 60 / 150; con el total daría 0,3
    assert primero.porcentaje_valido == pytest.approx(75)


def test_ca1_cada_punto_conserva_su_imagen_y_su_hora_utc():
    assert [(p.id_imagen, p.adquirida_utc) for p in armar_serie(DATOS)] == [
        ("IMG_A", datetime(2026, 9, 2, 14, 21, 26, tzinfo=timezone.utc)),
        ("IMG_B", datetime(2026, 9, 5, 14, 21, 26, tzinfo=timezone.utc)),
    ]


def test_ca1_un_lote_totalmente_tapado_no_tiene_ndvi():
    _, tapado = armar_serie(DATOS)

    assert tapado.ndvi_medio is None  # no 0: un 0 sería suelo desnudo o agua
    assert tapado.porcentaje_valido == 0


def test_listas_de_distinto_largo_son_un_error():
    with pytest.raises(ValueError):
        armar_serie({**DATOS, "suma_ndvi": [60.0]})


def test_sin_imagenes_la_serie_esta_vacia():
    assert armar_serie({nombre: [] for nombre in DATOS}) == []


def test_ca1_solo_quedan_los_puntos_con_al_menos_80_por_ciento_valido():
    justo, debajo, tapado = punto(800), punto(799), punto(0, ndvi=None)

    assert puntos_utiles([justo, debajo, tapado]) == [justo]


def test_ca1_un_punto_sin_ndvi_nunca_es_util():
    assert puntos_utiles([punto(0, ndvi=None)], minimo_pct=0) == []
