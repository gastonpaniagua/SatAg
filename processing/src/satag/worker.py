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
from datetime import date

import psycopg

from satag import cola
from satag.conexion import FaltaConfiguracionError, inicializar_ee, leer_url_base
from satag.lotes import Coordenada, LoteInvalidoError, a_geometria_ee, anillo_de_geometria
from satag.sentinel2 import fechas_con_imagen

ESPERA_SIN_TRABAJO_S = 5
# Tras un fallo que se puede reintentar, para no gastar los 3 intentos durante el mismo corte de red.
ESPERA_TRAS_FALLO_S = 30

# Fallos que se repetirían igual: no se reintentan y su mensaje le sirve al usuario.
ERRORES_PERMANENTES = (LoteInvalidoError,)

BuscarFechas = Callable[[list[Coordenada], date, date], Sequence[date]]

log = logging.getLogger("satag.worker")


def buscar_fechas_en_ee(anillo: list[Coordenada], desde: date, hasta: date) -> list[date]:
    return fechas_con_imagen(a_geometria_ee(anillo), desde, hasta)


def procesar_solicitud(conexion: psycopg.Connection, solicitud: cola.Solicitud, buscar_fechas: BuscarFechas) -> bool:
    """Busca las imágenes del rango y crea sus análisis. Devuelve False si falló y conviene esperar."""
    try:
        anillo = anillo_de_geometria(solicitud.geometria)
        fechas = buscar_fechas(anillo, solicitud.desde, solicitud.hasta)
        cola.completar_solicitud(conexion, solicitud, fechas)
        log.info("Solicitud %s: %s imágenes", solicitud.id, len(fechas))
        return True
    except Exception as error:
        return _resolver_error(conexion, "solicitud_analisis", solicitud.id, solicitud.intento, error)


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


def ciclo(conexion: psycopg.Connection, buscar_fechas: BuscarFechas) -> int | None:
    """Procesa un trabajo. Devuelve cuántos segundos esperar antes del próximo, o None si no había nada."""
    if rescatados := cola.rescatar(conexion):
        log.warning("Trabajos rescatados: %s", rescatados)
    solicitud = cola.tomar_solicitud(conexion)
    if solicitud is None:
        return None
    return 0 if procesar_solicitud(conexion, solicitud, buscar_fechas) else ESPERA_TRAS_FALLO_S


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--hasta-vaciar", action="store_true", help="Procesa lo pendiente y termina")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    try:
        url = leer_url_base(os.environ)
        inicializar_ee()
    except FaltaConfiguracionError as error:
        sys.exit(str(error))

    with psycopg.connect(url, autocommit=True) as conexion:
        log.info("Worker listo")
        while True:
            espera = ciclo(conexion, buscar_fechas_en_ee)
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
