"""Cola de trabajos en PostGIS, compartida con el backend (D1 y docs/04).

Las solicitudes y los análisis siguen el mismo ciclo: pendiente → en_proceso → un estado final.
Las conexiones se esperan en autocommit: cada función confirma lo suyo.
"""

import json
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from typing import Literal

from psycopg import Connection, sql

from satag.analisis import AnalisisImagen

MAXIMO_INTENTOS = 3
MINUTOS_RESCATE = 30

Tabla = Literal["solicitud_analisis", "analisis"]


class TrabajoPerdidoError(RuntimeError):
    """El trabajo ya no es de este worker: se borró, o se rescató y lo tomó otro."""


@dataclass(frozen=True)
class Solicitud:
    """Pedido de un usuario: analizar un lote en un rango de fechas (UTC, ambas inclusive)."""

    id: int
    intento: int
    lote_id: int
    desde: date
    hasta: date
    geometria: dict  # GeoJSON del lote


@dataclass(frozen=True)
class AnalisisPendiente:
    """Una imagen a procesar: el lote y la fecha (UTC)."""

    id: int
    intento: int
    fecha: date
    geometria: dict  # GeoJSON del lote


def tomar_solicitud(conexion: Connection) -> Solicitud | None:
    """Toma la solicitud pendiente más antigua, o None si no hay.

    FOR UPDATE SKIP LOCKED saltea las que otro worker está tomando en ese momento: nunca se reparte dos veces.
    """
    fila = conexion.execute(
        """
        UPDATE solicitud_analisis s
        SET estado = 'en_proceso', iniciado_en = now(), intentos = s.intentos + 1
        FROM lote l
        WHERE l.id = s.lote_id AND s.id = (
            SELECT id FROM solicitud_analisis WHERE estado = 'pendiente'
            ORDER BY creado_en, id LIMIT 1 FOR UPDATE SKIP LOCKED)
        RETURNING s.id, s.intentos, s.lote_id, s.desde, s.hasta, ST_AsGeoJSON(l.geom, 15)
        """
    ).fetchone()
    return None if fila is None else Solicitud(*fila[:5], geometria=json.loads(fila[5]))


def tomar_analisis(conexion: Connection) -> AnalisisPendiente | None:
    """Toma el análisis pendiente más antiguo, o None si no hay. Mismo criterio que tomar_solicitud."""
    fila = conexion.execute(
        """
        UPDATE analisis a
        SET estado = 'en_proceso', iniciado_en = now(), intentos = a.intentos + 1
        FROM lote l
        WHERE l.id = a.lote_id AND a.id = (
            SELECT id FROM analisis WHERE estado = 'pendiente'
            ORDER BY creado_en, id LIMIT 1 FOR UPDATE SKIP LOCKED)
        RETURNING a.id, a.intentos, a.fecha_imagen, ST_AsGeoJSON(l.geom, 15)
        """
    ).fetchone()
    return None if fila is None else AnalisisPendiente(*fila[:3], geometria=json.loads(fila[3]))


def terminar(conexion: Connection, tabla: Tabla, id_trabajo: int, intento: int, estado: str) -> None:
    """Pasa un trabajo a su estado final, solo si sigue siendo de este worker.

    El número de intento identifica quién lo tiene: si se rescató y lo tomó otro, el número ya cambió.
    """
    _cambiar_estado(conexion, tabla, id_trabajo, intento, estado, None)


def _cambiar_estado(
    conexion: Connection, tabla: Tabla, id_trabajo: int, intento: int, estado: str, mensaje: str | None
) -> None:
    consulta = sql.SQL(
        """
        UPDATE {} SET estado = %(estado)s, error_mensaje = %(mensaje)s,
            terminado_en = CASE WHEN %(estado)s = 'pendiente' THEN NULL ELSE now() END
        WHERE id = %(id)s AND estado = 'en_proceso' AND intentos = %(intento)s
        """
    ).format(sql.Identifier(tabla))
    datos = {"estado": estado, "mensaje": mensaje, "id": id_trabajo, "intento": intento}
    if conexion.execute(consulta, datos).rowcount != 1:
        raise TrabajoPerdidoError(f"{tabla} {id_trabajo} (intento {intento})")


def registrar_fallo(
    conexion: Connection, tabla: Tabla, id_trabajo: int, intento: int, mensaje: str, permanente: bool
) -> str:
    """Devuelve el trabajo a la cola, o lo pasa a error si no tiene sentido o no quedan reintentos."""
    if permanente or intento >= MAXIMO_INTENTOS:
        _cambiar_estado(conexion, tabla, id_trabajo, intento, "error", mensaje)
        return "error"
    _cambiar_estado(conexion, tabla, id_trabajo, intento, "pendiente", None)
    return "pendiente"


def rescatar(conexion: Connection) -> int:
    """Recupera los trabajos que quedaron a medias porque su worker se cayó. Devuelve cuántos.

    También cuenta los intentos: un trabajo que siempre tira abajo al worker no vuelve a la cola para siempre.
    """
    rescatados = 0
    for tabla in ("solicitud_analisis", "analisis"):
        rescatados += conexion.execute(
            sql.SQL(
                """
                UPDATE {} SET
                    estado = CASE WHEN intentos >= %(maximo)s THEN 'error' ELSE 'pendiente' END,
                    error_mensaje = CASE WHEN intentos >= %(maximo)s THEN 'El procesamiento se interrumpió varias veces' END,
                    terminado_en = CASE WHEN intentos >= %(maximo)s THEN now() END
                WHERE estado = 'en_proceso' AND iniciado_en < now() - make_interval(mins => %(minutos)s)
                """
            ).format(sql.Identifier(tabla)),
            {"maximo": MAXIMO_INTENTOS, "minutos": MINUTOS_RESCATE},
        ).rowcount
    return rescatados


def completar_solicitud(conexion: Connection, solicitud: Solicitud, fechas: Sequence[date]) -> None:
    """Crea un análisis por fecha y cierra la solicitud, todo en una transacción.

    Una fecha ya analizada no se repite (un análisis por lote y fecha), salvo que haya terminado en error:
    volver a pedirla la pone otra vez en la cola.
    """
    with conexion.transaction():
        terminar(
            conexion, "solicitud_analisis", solicitud.id, solicitud.intento, "hecha" if fechas else "sin_imagenes"
        )
        conexion.execute(
            """
            INSERT INTO analisis (solicitud_id, lote_id, fecha_imagen)
            SELECT %s, %s, unnest(%s::date[])
            ON CONFLICT (lote_id, fecha_imagen) DO UPDATE
            SET estado = 'pendiente', intentos = 0, error_mensaje = NULL, iniciado_en = NULL, terminado_en = NULL
            WHERE analisis.estado = 'error'
            """,
            (solicitud.id, solicitud.lote_id, list(fechas)),
        )


def guardar_resultado(conexion: Connection, trabajo: AnalisisPendiente, resultado: AnalisisImagen, png_ruta: str) -> None:
    """Guarda las estadísticas y las zonas, y cierra el análisis: todo o nada (HU-19 CA2)."""
    e, limites = resultado.estadisticas, resultado.limites
    with conexion.transaction():
        terminar(conexion, "analisis", trabajo.id, trabajo.intento, "hecho")
        conexion.execute(
            """
            INSERT INTO resultado_ndvi (analisis_id, imagen_id, adquirida_en, pixeles_total, pixeles_validos,
                ndvi_media, ndvi_desvio, ndvi_p10, ndvi_p50, ndvi_p90, png_ruta, png_limites)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, ST_MakeEnvelope(%s, %s, %s, %s, 4326))
            """,
            (
                trabajo.id, resultado.ndvi.id_imagen, resultado.ndvi.adquirida_utc, e.pixeles_total, e.pixeles_validos,
                e.media, e.desvio, e.p10, e.p50, e.p90, png_ruta,
                limites.oeste, limites.sur, limites.este, limites.norte,
            ),
        )
        for zona in resultado.medidas:
            geometria = json.dumps({"type": "Polygon", "coordinates": zona.anillos})
            conexion.execute(
                "INSERT INTO zona_anomala (analisis_id, tipo, geom, superficie_ha, ndvi_media) "
                "VALUES (%s, %s, ST_GeomFromGeoJSON(%s), %s, %s)",
                (trabajo.id, zona.tipo, geometria, zona.superficie_ha, zona.ndvi_medio),
            )
