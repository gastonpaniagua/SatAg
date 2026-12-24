"""Tests de la cola de trabajos y del worker contra PostGIS real (HU-19). Earth Engine se reemplaza por una función."""

import json
from datetime import date
from pathlib import Path

import psycopg
import pytest

from conftest import CARPETA_DATA
from satag import cola, worker
from satag.lotes import LoteInvalidoError

pytestmark = pytest.mark.postgis

DIA_2, DIA_5 = date(2026, 9, 2), date(2026, 9, 5)


@pytest.fixture
def con(conectar):
    return conectar()


@pytest.fixture
def lote(con):
    datos = json.loads((CARPETA_DATA / "lote-arroyo-cabral-01.geojson").read_text(encoding="utf-8"))
    return con.execute(
        """
        WITH u AS (INSERT INTO usuario (email, password_hash, nombre) VALUES ('ana@campo.com', 'hash', 'Ana') RETURNING id),
             e AS (INSERT INTO establecimiento (usuario_id, nombre) SELECT id, 'La Juanita' FROM u RETURNING id)
        INSERT INTO lote (establecimiento_id, nombre, geom) SELECT id, 'Lote 1', ST_GeomFromGeoJSON(%s) FROM e RETURNING id
        """,
        (json.dumps(datos["features"][0]["geometry"]),),
    ).fetchone()[0]


@pytest.fixture
def pedir(con, lote):
    def _pedir():
        return con.execute(
            "INSERT INTO solicitud_analisis (lote_id, desde, hasta) VALUES (%s, '2026-09-01', '2026-09-30') RETURNING id",
            (lote,),
        ).fetchone()[0]

    return _pedir


def fila(con, id_trabajo, tabla="solicitud_analisis"):
    return con.execute(
        f"SELECT estado, intentos, error_mensaje, iniciado_en IS NOT NULL, terminado_en IS NOT NULL FROM {tabla} WHERE id = %s",
        (id_trabajo,),
    ).fetchone()


def analisis(con):
    return con.execute("SELECT fecha_imagen, estado, intentos FROM analisis ORDER BY fecha_imagen").fetchall()


# --- Tomar trabajos (CA1) ------------------------------------------------------------

def test_ca1_toma_la_mas_antigua_con_los_datos_del_lote(con, lote, pedir):
    primera, _ = pedir(), pedir()

    s = cola.tomar_solicitud(con)

    assert (s.id, s.intento, s.lote_id, s.desde, s.hasta) == (primera, 1, lote, date(2026, 9, 1), date(2026, 9, 30))
    assert s.geometria["type"] == "Polygon" and len(s.geometria["coordinates"][0]) == 26
    assert fila(con, primera) == ("en_proceso", 1, None, True, False)


def test_ca1_dos_workers_nunca_toman_la_misma(con, conectar, pedir):
    primera, segunda = pedir(), pedir()
    otra = conectar()
    otra.execute("SET lock_timeout = '2s'")  # si esperara el bloqueo en vez de saltearlo, falla acá

    with con.transaction():  # el primer worker todavía no confirmó
        assert cola.tomar_solicitud(con).id == primera
        assert cola.tomar_solicitud(otra).id == segunda
        assert cola.tomar_solicitud(otra) is None


# --- Reintentos y rescate (CA1) ------------------------------------------------------

def test_ca1_un_fallo_transitorio_se_reintenta_hasta_tres_veces(con, pedir):
    id_solicitud = pedir()
    for intento in (1, 2):
        s = cola.tomar_solicitud(con)
        assert cola.registrar_fallo(con, "solicitud_analisis", s.id, s.intento, "red", permanente=False) == "pendiente"
        assert fila(con, id_solicitud) == ("pendiente", intento, None, True, False)

    s = cola.tomar_solicitud(con)
    assert cola.registrar_fallo(con, "solicitud_analisis", s.id, s.intento, "red", permanente=False) == "error"

    assert fila(con, id_solicitud) == ("error", 3, "red", True, True)
    assert cola.tomar_solicitud(con) is None


def test_ca1_un_fallo_permanente_no_se_reintenta(con, pedir):
    pedir()
    s = cola.tomar_solicitud(con)

    assert cola.registrar_fallo(con, "solicitud_analisis", s.id, s.intento, "lote inválido", permanente=True) == "error"

    assert fila(con, s.id) == ("error", 1, "lote inválido", True, True)


@pytest.mark.parametrize(
    ("minutos", "intentos", "estado"), [(29, 1, "en_proceso"), (31, 1, "pendiente"), (31, 2, "pendiente"), (31, 3, "error")]
)
def test_ca1_rescata_lo_que_dejo_un_worker_caido(con, pedir, lote, minutos, intentos, estado):
    id_solicitud = pedir()
    con.execute("INSERT INTO analisis (solicitud_id, lote_id, fecha_imagen) VALUES (%s, %s, %s)", (id_solicitud, lote, DIA_2))
    for tabla in ("solicitud_analisis", "analisis"):
        con.execute(
            f"UPDATE {tabla} SET estado = 'en_proceso', intentos = %s, iniciado_en = now() - make_interval(mins => %s)",
            (intentos, minutos),
        )

    assert cola.rescatar(con) == (0 if estado == "en_proceso" else 2)  # la solicitud y su análisis

    for tabla in ("solicitud_analisis", "analisis"):
        assert con.execute(f"SELECT estado, terminado_en IS NOT NULL FROM {tabla}").fetchone() == (estado, estado == "error")


# --- Completar una solicitud ---------------------------------------------------------

def test_ca1_crea_un_analisis_pendiente_por_imagen(con, pedir):
    pedir()

    cola.completar_solicitud(con, cola.tomar_solicitud(con), [DIA_2, DIA_5])

    assert analisis(con) == [(DIA_2, "pendiente", 0), (DIA_5, "pendiente", 0)]
    assert con.execute("SELECT estado, terminado_en IS NOT NULL FROM solicitud_analisis").fetchone() == ("hecha", True)


def test_ca1_sin_imagenes_en_el_rango(con, pedir):
    id_solicitud = pedir()

    cola.completar_solicitud(con, cola.tomar_solicitud(con), [])

    assert fila(con, id_solicitud)[0] == "sin_imagenes"
    assert analisis(con) == []


def test_ca1_pedir_de_nuevo_no_repite_lo_hecho_y_reintenta_lo_que_fallo(con, pedir):
    pedir()
    cola.completar_solicitud(con, cola.tomar_solicitud(con), [DIA_2, DIA_5])
    con.execute("UPDATE analisis SET estado = 'hecho', intentos = 1, terminado_en = now() WHERE fecha_imagen = %s", (DIA_2,))
    con.execute(
        "UPDATE analisis SET estado = 'error', intentos = 3, error_mensaje = 'red', iniciado_en = now(), terminado_en = now() "
        "WHERE fecha_imagen = %s", (DIA_5,),
    )

    pedir()
    cola.completar_solicitud(con, cola.tomar_solicitud(con), [DIA_2, DIA_5])

    assert analisis(con) == [(DIA_2, "hecho", 1), (DIA_5, "pendiente", 0)]
    id_dia_5 = con.execute("SELECT id FROM analisis WHERE fecha_imagen = %s", (DIA_5,)).fetchone()[0]
    assert fila(con, id_dia_5, "analisis") == ("pendiente", 0, None, False, False)


def test_ca1_si_falla_al_crear_los_analisis_la_solicitud_no_queda_hecha(con, pedir):
    id_solicitud = pedir()

    with pytest.raises(psycopg.errors.NotNullViolation):
        cola.completar_solicitud(con, cola.tomar_solicitud(con), [DIA_2, None])

    assert fila(con, id_solicitud)[0] == "en_proceso"


def test_ca1_un_worker_que_perdio_el_trabajo_no_escribe_nada(con, pedir):
    id_solicitud = pedir()
    lento = cola.tomar_solicitud(con)
    con.execute("UPDATE solicitud_analisis SET iniciado_en = now() - interval '31 minutes'")
    cola.rescatar(con)
    cola.tomar_solicitud(con)  # la toma otro worker

    with pytest.raises(cola.TrabajoPerdidoError):
        cola.completar_solicitud(con, lento, [DIA_2])

    assert analisis(con) == []
    assert fila(con, id_solicitud)[:2] == ("en_proceso", 2)


SIN_MAPAS = Path("no-se-usa")


def buscando(funcion):
    """Satélite de prueba para los tests que solo procesan solicitudes."""
    return worker.Satelite(buscar_fechas=funcion, analizar=None)


# --- Worker --------------------------------------------------------------------------

def test_ciclo_procesa_un_pedido(con, pedir):
    pedir()
    recibido = []

    def buscar(anillo, desde, hasta):
        recibido.append((len(anillo), desde, hasta))
        return [DIA_2]

    assert worker.ciclo(con, buscando(buscar), SIN_MAPAS) == 0
    assert recibido == [(26, date(2026, 9, 1), date(2026, 9, 30))]
    assert analisis(con) == [(DIA_2, "pendiente", 0)]


def test_un_fallo_de_red_espera_y_no_le_muestra_el_detalle_tecnico_al_usuario(con, pedir):
    id_solicitud = pedir()

    def sin_red(*_):
        raise ConnectionError("https://earthengine.googleapis.com timeout")

    assert [worker.ciclo(con, buscando(sin_red), SIN_MAPAS) for _ in range(3)] == [worker.ESPERA_TRAS_FALLO_S, worker.ESPERA_TRAS_FALLO_S, 0]
    estado, _, mensaje, *_ = fila(con, id_solicitud)
    assert estado == "error" and "Earth Engine" in mensaje and "https" not in mensaje


def test_un_lote_invalido_termina_en_error_con_su_motivo(con, pedir):
    id_solicitud = pedir()

    def invalido(*_):
        raise LoteInvalidoError("El polígono no sirve.")

    assert worker.ciclo(con, buscando(invalido), SIN_MAPAS) == 0
    assert fila(con, id_solicitud)[:3] == ("error", 1, "El polígono no sirve.")


@pytest.mark.parametrize("falla", [False, True], ids=["al-guardar", "al-anotar-el-fallo"])
def test_si_borran_el_lote_mientras_se_procesa_se_descarta(con, pedir, falla):
    pedir()

    def buscar(*_):
        con.execute("DELETE FROM lote")
        if falla:
            raise ConnectionError("red")
        return [DIA_2]

    assert worker.ciclo(con, buscando(buscar), SIN_MAPAS) == 0
    assert analisis(con) == []


def test_si_se_cae_la_base_el_worker_no_lo_disimula(con, pedir):
    pedir()

    def base_caida(*_):
        raise psycopg.OperationalError("se cortó la conexión")

    with pytest.raises(psycopg.OperationalError):
        worker.ciclo(con, buscando(base_caida), SIN_MAPAS)


def test_el_ciclo_rescata_antes_de_tomar(con, pedir):
    pedir()
    cola.tomar_solicitud(con)
    con.execute("UPDATE solicitud_analisis SET iniciado_en = now() - interval '31 minutes'")

    assert worker.ciclo(con, buscando(lambda *_: []), SIN_MAPAS) == 0
