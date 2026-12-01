"""Tests unitarios del script analizar_ndvi (HU-04 CA5, HU-05 CA1-CA2, HU-06 CA1 y CA4). Sin Earth Engine."""

from datetime import date, datetime, timezone
from pathlib import Path

import numpy as np
import pytest

from satag.analizar_ndvi import (
    AVISO_NDVI,
    SinPixelesValidosError,
    formatear_resumen,
    leer_argumentos,
    rutas_de_salida,
    verificar_que_hay_datos,
)
from satag.estadisticas import EstadisticasNdvi
from satag.ndvi import NdviLote, Ventana


def ndvi_de_prueba() -> NdviLote:
    return NdviLote(
        valores=np.zeros((1, 1), dtype=np.float32),
        dentro=np.ones((1, 1), dtype=bool),
        ventana=Ventana(crs="EPSG:32720", transform=(10, 0, 0, 0, -10, 0), ancho=1, alto=1),
        id_imagen="ID_DE_PRUEBA",
        adquirida_utc=datetime(2026, 11, 9, 14, 21, 54, tzinfo=timezone.utc),
    )


ESTADISTICAS = EstadisticasNdvi(
    pixeles_total=200, pixeles_validos=150, media=0.18329, desvio=0.02684, p10=0.17122, p50=0.17899, p90=0.19236
)


def test_rutas_de_salida_mapa_overlay_y_limites():
    rutas = rutas_de_salida(Path("salida"), "arroyo-cabral-01", date(2026, 11, 9))

    assert rutas.mapa == Path("salida/arroyo-cabral-01_2026-11-09_ndvi.png")
    assert rutas.overlay == Path("salida/arroyo-cabral-01_2026-11-09_ndvi_overlay.png")
    assert rutas.limites == Path("salida/arroyo-cabral-01_2026-11-09_ndvi_overlay.json")


def test_resumen_muestra_imagen_hora_utc_estadisticas_y_archivos():
    rutas = rutas_de_salida(Path("salida"), "lote-x", date(2026, 11, 9))

    resumen = formatear_resumen("Lote X", ndvi_de_prueba(), ESTADISTICAS, rutas)

    assert "Imagen: ID_DE_PRUEBA  |  2026-11-09 14:21 UTC" in resumen
    assert "Píxeles del lote: 200  |  válidos: 150 (75.0 %)" in resumen
    assert "NDVI  media 0.183  |  desvío 0.027" in resumen
    assert "p10 0.171  |  p50 0.179  |  p90 0.192" in resumen
    assert str(rutas.overlay) in resumen and str(rutas.limites) in resumen


def test_resumen_aclara_que_el_ndvi_no_diagnostica():
    rutas = rutas_de_salida(Path("salida"), "lote-x", date(2026, 11, 9))
    resumen = formatear_resumen("Lote X", ndvi_de_prueba(), ESTADISTICAS, rutas)
    assert resumen.endswith(AVISO_NDVI)
    assert "no diagnostica" in AVISO_NDVI


def test_sin_pixeles_validos_corta_el_analisis_con_un_mensaje_claro():
    tapado = EstadisticasNdvi(pixeles_total=200, pixeles_validos=0, media=None, desvio=None, p10=None, p50=None, p90=None)

    with pytest.raises(SinPixelesValidosError, match="2026-10-12"):
        verificar_que_hay_datos(tapado, date(2026, 10, 12))


def test_con_al_menos_un_pixel_valido_sigue():
    verificar_que_hay_datos(ESTADISTICAS, date(2026, 11, 9))  # no lanza


def test_argumentos():
    args = leer_argumentos(["lote.geojson", "--fecha", "2026-11-09"])
    assert (args.lote, args.fecha) == (Path("lote.geojson"), date(2026, 11, 9))
