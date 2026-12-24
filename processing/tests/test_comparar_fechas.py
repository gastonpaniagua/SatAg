"""Tests unitarios del comando comparar_fechas (HU-14). Datos fijos, sin Earth Engine."""

from datetime import date, datetime, timezone
from pathlib import Path

import numpy as np
import pytest

from conftest import CARPETA_FIXTURES
from satag.analisis import SuperficieInsuficienteError
from satag.analizar_ndvi import AVISO_NDVI
from satag.comparar_fechas import comparar, formatear_comparacion, leer_argumentos, verificar_superficie_comparable
from satag.diferencia import FechasNoComparablesError, calcular_diferencia
from satag.estadisticas import EstadisticasNdvi, calcular_estadisticas
from satag.ndvi import NdviLote, Ventana


def ndvi(dia, valores):
    valores = np.array([valores], dtype=np.float32)
    return NdviLote(
        valores=valores,
        dentro=np.ones(valores.shape, dtype=bool),
        ventana=Ventana("EPSG:32720", (10.0, 0, 0.0, 0, -10.0, 0.0), ancho=valores.shape[1], alto=1),
        id_imagen=f"IMG_{dia:02}",
        adquirida_utc=datetime(2026, 9, dia, 14, 21, tzinfo=timezone.utc),
    )


def test_ca1_el_resumen_compara_los_mismos_pixeles_en_las_dos_fechas():
    # El tercer píxel falta en la fecha final: tampoco cuenta en el NDVI medio inicial (daría 0,667 y no 0,8).
    d = calcular_diferencia(ndvi(2, [0.8, 0.8, 0.4]), ndvi(22, [0.3, 0.2, np.nan]))

    texto = formatear_comparacion("Lote X", d, calcular_estadisticas(d.valores, d.dentro), Path("mapa.png"))

    assert "Inicial: 2026-09-02 14:21 UTC  |  IMG_02" in texto
    assert "Final:   2026-09-22 14:21 UTC  |  IMG_22" in texto
    assert "dato en las dos fechas: 2 de 3 (66.7 %)" in texto
    assert "NDVI medio: 0.800 → 0.250" in texto
    assert "media -0.550" in texto
    assert texto.endswith(AVISO_NDVI)


def test_una_suba_lleva_signo_mas():
    d = calcular_diferencia(ndvi(2, [0.2]), ndvi(22, [0.5]))
    assert "media +0.300" in formatear_comparacion(
        "Lote X", d, calcular_estadisticas(d.valores, d.dentro), Path("mapa.png")
    )


def con_validos(validos):
    return EstadisticasNdvi(1000, validos, media=0.1, desvio=0.1, p10=0.0, p50=0.1, p90=0.2)


def test_ca1_no_compara_si_queda_poca_superficie_en_comun():
    verificar_superficie_comparable(con_validos(800))  # justo en el mínimo: no lanza
    with pytest.raises(SuperficieInsuficienteError, match=r"79\.9 % del lote tiene dato en las dos fechas"):
        verificar_superficie_comparable(con_validos(799))


@pytest.mark.parametrize("final", [date(2026, 9, 2), date(2026, 9, 1)], ids=["misma-fecha", "orden-inverso"])
def test_controla_el_orden_antes_de_leer_el_lote_o_consultar_earth_engine(final, tmp_path):
    with pytest.raises(FechasNoComparablesError, match="anterior"):
        comparar(Path("no-existe.geojson"), date(2026, 9, 2), final, tmp_path)


def test_argumentos():
    args = leer_argumentos(["lote.geojson", "--inicial", "2026-09-02", "--final", "2026-09-22"])
    assert (args.lote, args.inicial, args.final) == (Path("lote.geojson"), date(2026, 9, 2), date(2026, 9, 22))


def test_ca1_dos_fechas_validas_con_nubes_en_lugares_distintos_no_se_comparan(monkeypatch, tmp_path):
    # Cada fecha ve el 80 % del lote (alcanza), pero solo comparten el 60 %.
    nan = np.nan
    por_fecha = {
        date(2026, 9, 2): ndvi(2, [nan, nan, *[0.8] * 8]),
        date(2026, 9, 22): ndvi(22, [*[0.3] * 8, nan, nan]),
    }
    monkeypatch.setattr("satag.comparar_fechas.a_geometria_ee", lambda anillo: None)
    monkeypatch.setattr("satag.comparar_fechas.ndvi_del_lote", lambda lote, fecha: por_fecha[fecha])

    with pytest.raises(SuperficieInsuficienteError, match=r"60\.0 % del lote tiene dato en las dos fechas"):
        comparar(CARPETA_FIXTURES / "lote_valido.geojson", date(2026, 9, 2), date(2026, 9, 22), tmp_path)

    assert list(tmp_path.iterdir()) == []
