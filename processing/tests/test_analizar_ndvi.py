"""Tests unitarios del script analizar_ndvi (HU-04 CA5, HU-05 CA1-CA2, HU-06 CA1 y CA4). Sin Earth Engine."""

from datetime import date, datetime, timezone
from pathlib import Path

import numpy as np
import pytest

from satag.analisis import SuperficieInsuficienteError, verificar_superficie_valida
from satag.analizar_ndvi import (
    AVISO_NDVI,
    formatear_resumen,
    formatear_zonas,
    leer_argumentos,
    rutas_de_salida,
)
from satag.anomalias import AnomaliasNdvi
from satag.estadisticas import EstadisticasNdvi
from satag.ndvi import NdviLote, Ventana
from satag.poligonos import ZonaMedida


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


def test_rutas_de_salida_mapa_overlay_limites_y_zonas():
    rutas = rutas_de_salida(Path("salida"), "arroyo-cabral-01", date(2026, 11, 9))

    assert rutas.mapa == Path("salida/arroyo-cabral-01_2026-11-09_ndvi.png")
    assert rutas.overlay == Path("salida/arroyo-cabral-01_2026-11-09_ndvi_overlay.png")
    assert rutas.limites == Path("salida/arroyo-cabral-01_2026-11-09_ndvi_overlay.json")
    assert rutas.zonas == Path("salida/arroyo-cabral-01_2026-11-09_ndvi_zonas.geojson")


def test_resumen_muestra_imagen_hora_utc_estadisticas_y_archivos():
    rutas = rutas_de_salida(Path("salida"), "lote-x", date(2026, 11, 9))

    resumen = formatear_resumen("Lote X", ndvi_de_prueba(), ESTADISTICAS, "TEXTO DE ZONAS", rutas)

    assert "Imagen: ID_DE_PRUEBA  |  2026-11-09 14:21 UTC" in resumen
    assert "Píxeles del lote: 200  |  válidos: 150 (75.0 %)" in resumen
    assert "NDVI  media 0.183  |  desvío 0.027" in resumen
    assert "p10 0.171  |  p50 0.179  |  p90 0.192" in resumen
    assert str(rutas.overlay) in resumen and str(rutas.limites) in resumen
    assert "TEXTO DE ZONAS" in resumen and str(rutas.zonas) in resumen


def test_resumen_aclara_que_el_ndvi_no_diagnostica():
    rutas = rutas_de_salida(Path("salida"), "lote-x", date(2026, 11, 9))
    resumen = formatear_resumen("Lote X", ndvi_de_prueba(), ESTADISTICAS, "TEXTO DE ZONAS", rutas)
    assert resumen.endswith(AVISO_NDVI)
    assert "no diagnostica" in AVISO_NDVI


def anomalias_de_prueba() -> AnomaliasNdvi:
    vacia = np.zeros((1, 1), dtype=bool)
    return AnomaliasNdvi(baja=vacia, alta=vacia, mediana=0.704, umbral=0.10)


def test_hu10_hu11_tabla_de_zonas_con_tipo_superficie_y_ndvi_medio():
    zonas = [ZonaMedida("baja", [], 8.3214, 0.5621), ZonaMedida("alta", [], 1.2821, 0.8231)]

    lineas = formatear_zonas(anomalias_de_prueba(), zonas).splitlines()

    assert lineas[0] == (
        "Zonas anómalas: 2 (más de 0.10 de diferencia con la mediana del lote (0.704), desde 0.20 ha)"
    )
    assert lineas[2].split() == ["1", "NDVI", "bajo", "8.32", "ha", "0.562"]
    assert lineas[3].split() == ["2", "NDVI", "alto", "1.28", "ha", "0.823"]


def test_hu10_sin_zonas_lo_dice_y_no_muestra_la_tabla():
    texto = formatear_zonas(anomalias_de_prueba(), [])

    assert texto.startswith("Zonas anómalas: ninguna (más de 0.10")
    assert len(texto.splitlines()) == 1


def con_validos(validos: int, total: int = 1000) -> EstadisticasNdvi:
    return EstadisticasNdvi(pixeles_total=total, pixeles_validos=validos, media=0.5, desvio=0.1, p10=0.4, p50=0.5, p90=0.6)


def test_hu09_ca3_lote_totalmente_tapado_corta_con_un_mensaje_claro():
    tapado = EstadisticasNdvi(pixeles_total=200, pixeles_validos=0, media=None, desvio=None, p10=None, p50=None, p90=None)

    with pytest.raises(SuperficieInsuficienteError, match=r"2026-10-12 tiene 0\.0 % del lote"):
        verificar_superficie_valida(tapado, date(2026, 10, 12))


def test_hu09_ca1_por_debajo_del_minimo_corta_e_informa_el_porcentaje():
    with pytest.raises(SuperficieInsuficienteError, match=r"51\.8 % del lote .*mínimo: 80 %"):
        verificar_superficie_valida(con_validos(518), date(2026, 9, 10))


@pytest.mark.parametrize("validos", [800, 887, 1000])
def test_hu09_ca1_desde_el_minimo_inclusive_sigue(validos):
    verificar_superficie_valida(con_validos(validos), date(2026, 10, 5))  # no lanza


def test_hu09_ca1_apenas_por_debajo_del_minimo_corta():
    with pytest.raises(SuperficieInsuficienteError):
        verificar_superficie_valida(con_validos(799), date(2026, 10, 5))


def test_hu09_ca2_el_minimo_es_80():
    from satag.estadisticas import MINIMO_VALIDO_PCT

    assert MINIMO_VALIDO_PCT == 80.0


def test_argumentos():
    args = leer_argumentos(["lote.geojson", "--fecha", "2026-11-09"])
    assert (args.lote, args.fecha) == (Path("lote.geojson"), date(2026, 11, 9))
