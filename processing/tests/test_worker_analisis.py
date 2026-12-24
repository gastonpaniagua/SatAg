"""Tests del análisis de imágenes en el worker contra PostGIS real (HU-19 CA2, HU-11). Sin Earth Engine."""

import json
from dataclasses import replace
from datetime import date, datetime, timezone

import numpy as np
import psycopg
import pytest

from conftest import CARPETA_DATA
from satag import cola, worker
from satag.analisis import AnalisisImagen, SuperficieInsuficienteError
from satag.anomalias import agrupar_en_zonas, detectar_anomalias
from satag.estadisticas import calcular_estadisticas
from satag.mapa import LimitesGeo
from satag.ndvi import NdviLote, Ventana
from satag.nubes import SinCloudScoreError
from satag.poligonos import ZonaMedida, a_coordenadas_utm, anillos_de_zona

pytestmark = pytest.mark.postgis

FECHA = date(2026, 9, 2)
VENTANA = Ventana("EPSG:32720", (10.0, 0, 461480.0, 0, -10.0, 6401720.0), ancho=12, alto=12)
CUADRADO = [(-63.41, -32.53), (-63.40, -32.53), (-63.40, -32.52), (-63.41, -32.52), (-63.41, -32.53)]
HUECO = [(-63.407, -32.527), (-63.407, -32.523), (-63.403, -32.523), (-63.403, -32.527), (-63.407, -32.527)]


def resultado(medidas=()):
    valores = np.full((12, 12), 0.8, dtype=np.float32)
    valores[0, :6] = 0.2
    dentro = np.ones((12, 12), dtype=bool)
    return AnalisisImagen(
        ndvi=NdviLote(valores, dentro, VENTANA, "IMG_1", datetime(2026, 9, 2, 14, 21, 54, tzinfo=timezone.utc)),
        estadisticas=calcular_estadisticas(valores, dentro),
        anomalias=detectar_anomalias(valores, dentro),
        zonas={},
        medidas=medidas,
        limites=LimitesGeo(sur=-32.54, oeste=-63.42, norte=-32.51, este=-63.39, desvio_max_m=1.0),
    )


@pytest.fixture
def con(conectar):
    return conectar()


@pytest.fixture
def id_analisis(con):
    """Un análisis pendiente del lote real."""
    datos = json.loads((CARPETA_DATA / "lote-arroyo-cabral-01.geojson").read_text(encoding="utf-8"))
    return con.execute(
        """
        WITH u AS (INSERT INTO usuario (email, password_hash, nombre) VALUES ('ana@campo.com', 'hash', 'Ana') RETURNING id),
             e AS (INSERT INTO establecimiento (usuario_id, nombre) SELECT id, 'La Juanita' FROM u RETURNING id),
             l AS (INSERT INTO lote (establecimiento_id, nombre, geom)
                   SELECT id, 'Lote 1', ST_GeomFromGeoJSON(%s) FROM e RETURNING id),
             s AS (INSERT INTO solicitud_analisis (lote_id, desde, hasta, estado)
                   SELECT id, '2026-09-01', '2026-09-30', 'hecha' FROM l RETURNING id, lote_id)
        INSERT INTO analisis (solicitud_id, lote_id, fecha_imagen) SELECT id, lote_id, %s FROM s RETURNING id
        """,
        (json.dumps(datos["features"][0]["geometry"]), FECHA),
    ).fetchone()[0]


def ciclo(con, carpeta, analizar):
    return worker.ciclo(con, worker.Satelite(buscar_fechas=None, analizar=analizar), carpeta)


def falla_con(error):
    def analizar(*_):
        raise error

    return analizar


def estado(con):
    return con.execute("SELECT estado, intentos, error_mensaje FROM analisis").fetchone()


def cantidad(con, tabla):
    return con.execute(f"SELECT count(*) FROM {tabla}").fetchone()[0]


def test_ca2_guarda_estadisticas_zonas_y_mapa(con, id_analisis, tmp_path):
    zonas = [ZonaMedida("baja", [CUADRADO, HUECO], 0.6, 0.2), ZonaMedida("alta", [CUADRADO], 0.3, 0.95)]
    recibido = []

    def analizar(anillo, fecha):
        recibido.append((len(anillo), fecha))
        return resultado(zonas)

    assert ciclo(con, tmp_path / "mapas", analizar) == 0
    assert ciclo(con, tmp_path / "mapas", analizar) is None  # no queda nada

    assert recibido == [(26, FECHA)]
    assert estado(con) == ("hecho", 1, None)
    *datos, limites = con.execute(
        "SELECT analisis_id, imagen_id, adquirida_en, pixeles_total, pixeles_validos, ndvi_media::float, ndvi_desvio::float, "
        "ndvi_p10::float, ndvi_p50::float, ndvi_p90::float, png_ruta, ST_Extent(png_limites)::text FROM resultado_ndvi "
        "GROUP BY analisis_id"
    ).fetchone()
    # 6 píxeles de 0,2 y 138 de 0,8: media 0,775 y desvío 0,1199.
    assert datos == [id_analisis, "IMG_1", datetime(2026, 9, 2, 14, 21, 54, tzinfo=timezone.utc), 144, 144,
                     0.775, 0.1199, 0.8, 0.8, 0.8, f"analisis-{id_analisis}.png"]
    assert limites == "BOX(-63.42 -32.54,-63.39 -32.51)"
    guardadas = con.execute(
        "SELECT tipo, superficie_ha::float, ndvi_media::float, ST_NumInteriorRings(geom) FROM zona_anomala ORDER BY id"
    ).fetchall()
    assert guardadas == [("baja", 0.6, 0.2, 1), ("alta", 0.3, 0.95, 0)]
    assert (tmp_path / "mapas" / f"analisis-{id_analisis}.png").read_bytes().startswith(b"\x89PNG")


def test_ca2_si_falla_una_zona_no_queda_nada_a_medias(con, id_analisis, tmp_path):
    cruzada = [(-63.41, -32.53), (-63.40, -32.52), (-63.40, -32.53), (-63.41, -32.52), (-63.41, -32.53)]
    zonas = [ZonaMedida("baja", [CUADRADO], 0.6, 0.2), ZonaMedida("alta", [cruzada], 0.3, 0.95)]

    with pytest.raises(psycopg.errors.CheckViolation):
        cola.guardar_resultado(con, cola.tomar_analisis(con), resultado(zonas), "x.png")

    assert estado(con)[0] == "en_proceso"
    assert (cantidad(con, "resultado_ndvi"), cantidad(con, "zona_anomala")) == (0, 0)


def test_ca2_un_worker_que_perdio_el_analisis_no_lo_pisa(con, id_analisis):
    lento = cola.tomar_analisis(con)

    with pytest.raises(cola.TrabajoPerdidoError):
        cola.guardar_resultado(con, replace(lento, intento=lento.intento + 1), resultado(), "x.png")

    assert cantidad(con, "resultado_ndvi") == 0


def test_con_nubes_queda_sin_datos(con, id_analisis, tmp_path):
    assert ciclo(con, tmp_path, falla_con(SuperficieInsuficienteError("51,8 %"))) == 0

    assert estado(con) == ("sin_datos", 1, None)
    assert list(tmp_path.iterdir()) == []


def test_sin_cloud_score_queda_en_error_con_su_motivo(con, id_analisis, tmp_path):
    assert ciclo(con, tmp_path, falla_con(SinCloudScoreError("Todavía no tiene Cloud Score+"))) == 0

    assert estado(con) == ("error", 1, "Todavía no tiene Cloud Score+")


def test_un_fallo_de_red_vuelve_a_la_cola(con, id_analisis, tmp_path):
    assert ciclo(con, tmp_path, falla_con(ConnectionError("red"))) == worker.ESPERA_TRAS_FALLO_S

    assert estado(con) == ("pendiente", 1, None)


def test_dos_workers_nunca_toman_el_mismo_analisis(con, conectar, id_analisis):
    otra = conectar()
    otra.execute("SET lock_timeout = '2s'")

    with con.transaction():
        assert cola.tomar_analisis(con).id == id_analisis
        assert cola.tomar_analisis(otra) is None


def test_hu11_los_contornos_de_cualquier_zona_son_poligonos_validos_para_postgis(con):
    # 60 manchas al azar (semilla fija): incluyen huecos y píxeles que se tocan solo por la esquina.
    azar = np.random.default_rng(2026)
    zonas = [z for _ in range(60) for z in agrupar_en_zonas(azar.random((12, 12)) < 0.62, minimo_pixeles=1)]
    con_huecos = 0

    for zona in zonas:
        anillos = anillos_de_zona(zona.pixeles)
        con_huecos += len(anillos) > 1
        poligono = json.dumps({"type": "Polygon", "coordinates": [a_coordenadas_utm(a, VENTANA) for a in anillos]})
        valida, area = con.execute(
            "SELECT ST_IsValid(ST_Transform(g, 4326)), ST_Area(g) FROM (SELECT ST_SetSRID(ST_GeomFromGeoJSON(%s), 32720) g)",
            (poligono,),
        ).fetchone()
        assert valida, anillos
        assert area == pytest.approx(100 * zona.pixeles.sum())  # cada píxel mide 10 x 10 m

    assert con_huecos > 20
