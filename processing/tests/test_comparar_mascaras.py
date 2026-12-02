"""Tests unitarios del comando comparar_mascaras (HU-07 CA5). Sin Earth Engine."""

from datetime import date

from satag.comparar_mascaras import formatear_fila, leer_argumentos
from satag.nubes import ComparacionMascaras


def test_fila_con_porcentajes_del_lote():
    c = ComparacionMascaras(pixeles_lote=200, despejado_cloud_score=100, despejado_scl=0,
                            coinciden=100, solo_cloud_score=100, solo_scl=0)
    assert formatear_fila(date(2026, 9, 10), c) == "2026-09-10       50.0        0.0       50.0       50.0        0.0"


def test_varias_fechas_y_umbral_opcional():
    args = leer_argumentos(["l.geojson", "--fechas", "2026-09-10", "2026-10-15", "--umbral", "0.5"])
    assert args.fechas == [date(2026, 9, 10), date(2026, 10, 15)]
    assert args.umbral == 0.5
    assert leer_argumentos(["l.geojson", "--fechas", "2026-09-10"]).umbral == 0.60
