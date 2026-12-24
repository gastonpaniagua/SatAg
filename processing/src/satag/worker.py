"""Worker: toma los pedidos de análisis de la base y los procesa (docs/04).

Uso (desde la carpeta processing, con el venv activado, EE_PROJECT y DATABASE_URL cargadas):
    python -m satag.worker                 # queda esperando pedidos; se corta con Ctrl + C
    python -m satag.worker --hasta-vaciar  # procesa lo pendiente y termina
"""

import argparse
import logging
import os
import sys
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import ee
import psycopg

from satag import cola
from satag.analisis import AnalisisImagen, SuperficieInsuficienteError, analizar_imagen
from satag.analizar_ndvi import CARPETA_SALIDA
from satag.conexion import FaltaConfiguracionError, inicializar_ee, leer_url_base
from satag.lotes import Coordenada, LoteInvalidoError, a_geometria_ee, anillo_de_geometria
from satag.mapa import guardar_overlay
from satag.nubes import SinCloudScoreError
from satag.sentinel2 import SinImagenError, fechas_con_imagen

ESPERA_SIN_TRABAJO_S = 5
# Tras un fallo que se puede reintentar, para no gastar los 3 intentos durante el mismo corte de red.
ESPERA_TRAS_FALLO_S = 30

# Fallos que se repetirían igual: no se reintentan y su mensaje le sirve al usuario.
# Sin Cloud Score+ (imagen muy reciente) queda en error: al volver a pedir la fecha, se intenta de nuevo.
ERRORES_PERMANENTES = (LoteInvalidoError, SinImagenError, SinCloudScoreError)
# Un pedido colgado no puede durar más que el rescate de la cola.
LIMITE_PEDIDO_EE_MS = 5 * 60 * 1000

# Carpeta compartida con el backend. En la base se guarda solo el nombre del archivo.
VARIABLE_MAPAS = "CARPETA_MAPAS"

log = logging.getLogger("satag.worker")


@dataclass(frozen=True)
class Satelite:
    """Lo que el worker le pide a Earth Engine. Los tests lo reemplazan por datos fijos."""

    buscar_fechas: Callable[[list[Coordenada], date, date], Sequence[date]]
    analizar: Callable[[list[Coordenada], date], AnalisisImagen]


EARTH_ENGINE = Satelite(
    buscar_fechas=lambda anillo, desde, hasta: fechas_con_imagen(a_geometria_ee(anillo), desde, hasta),
    analizar=analizar_imagen,
)


def procesar_solicitud(conexion: psycopg.Connection, solicitud: cola.Solicitud, satelite: Satelite) -> bool:
    """Busca las imágenes del rango y crea sus análisis. Devuelve False si falló y conviene esperar."""
    try:
        anillo = anillo_de_geometria(solicitud.geometria)
        fechas = satelite.buscar_fechas(anillo, solicitud.desde, solicitud.hasta)
        cola.completar_solicitud(conexion, solicitud, fechas)
        log.info("Solicitud %s: %s imágenes", solicitud.id, len(fechas))
        return True
    except Exception as error:
        return _resolver_error(conexion, "solicitud_analisis", solicitud.id, solicitud.intento, error)


def procesar_analisis(
    conexion: psycopg.Connection, trabajo: cola.AnalisisPendiente, satelite: Satelite, carpeta_mapas: Path
) -> bool:
    """Analiza una imagen y guarda el resultado. Devuelve False si falló y conviene esperar."""
    try:
        anillo = anillo_de_geometria(trabajo.geometria)
        try:
            resultado = satelite.analizar(anillo, trabajo.fecha)
        except SuperficieInsuficienteError:
            cola.terminar(conexion, "analisis", trabajo.id, trabajo.intento, "sin_datos")
            log.info("Análisis %s (%s): sin datos por nubes", trabajo.id, trabajo.fecha)
            return True
        # El mapa va primero: cuando la base diga "hecho", el archivo ya existe. Un reintento lo pisa.
        nombre_mapa = f"analisis-{trabajo.id}.png"
        guardar_overlay(resultado.ndvi.valores, carpeta_mapas / nombre_mapa)
        cola.guardar_resultado(conexion, trabajo, resultado, nombre_mapa)
        log.info("Análisis %s (%s): hecho, %s zonas", trabajo.id, trabajo.fecha, len(resultado.medidas))
        return True
    except Exception as error:
        return _resolver_error(conexion, "analisis", trabajo.id, trabajo.intento, error)


def _resolver_error(conexion: psycopg.Connection, tabla: cola.Tabla, id_trabajo: int, intento: int, error: Exception) -> bool:
    if isinstance(error, psycopg.OperationalError):
        raise error  # sin base no se puede anotar nada: el trabajo se rescata después
    if isinstance(error, cola.TrabajoPerdidoError):
        log.warning("Se descarta un trabajo que ya no es de este worker: %s", error)
        return True
    permanente = isinstance(error, ERRORES_PERMANENTES)
    # El detalle técnico va al registro; al usuario, un mensaje que entienda.
    log.error("Falló %s %s (intento %s)", tabla, id_trabajo, intento, exc_info=error)
    mensaje = str(error) if permanente else "No se pudo consultar Earth Engine. Probá pedirlo de nuevo más tarde."
    try:
        return cola.registrar_fallo(conexion, tabla, id_trabajo, intento, mensaje, permanente) == "error"
    except cola.TrabajoPerdidoError:
        return True


def ciclo(conexion: psycopg.Connection, satelite: Satelite, carpeta_mapas: Path) -> int | None:
    """Procesa un trabajo: primero las solicitudes, que son rápidas y crean los análisis. Devuelve cuántos segundos esperar antes del próximo, o None si no había nada."""
    if rescatados := cola.rescatar(conexion):
        log.warning("Trabajos rescatados: %s", rescatados)
    solicitud = cola.tomar_solicitud(conexion)
    if solicitud is not None:
        bien = procesar_solicitud(conexion, solicitud, satelite)
    else:
        trabajo = cola.tomar_analisis(conexion)
        if trabajo is None:
            return None
        bien = procesar_analisis(conexion, trabajo, satelite, carpeta_mapas)
    return 0 if bien else ESPERA_TRAS_FALLO_S


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--hasta-vaciar", action="store_true", help="Procesa lo pendiente y termina")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    try:
        url = leer_url_base(os.environ)
        inicializar_ee()
        ee.data.setDeadline(LIMITE_PEDIDO_EE_MS)
    except FaltaConfiguracionError as error:
        sys.exit(str(error))

    carpeta_mapas = Path(os.environ.get(VARIABLE_MAPAS) or CARPETA_SALIDA / "mapas")
    with psycopg.connect(url, autocommit=True) as conexion:
        log.info("Worker listo")
        while True:
            espera = ciclo(conexion, EARTH_ENGINE, carpeta_mapas)
            if espera is None:
                if args.hasta_vaciar:
                    return
                espera = ESPERA_SIN_TRABAJO_S
            time.sleep(espera)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        log.info("Worker detenido")
