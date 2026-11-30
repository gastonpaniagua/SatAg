"""Lista las imágenes Sentinel-2 disponibles para un lote en un rango de fechas.

Uso (desde la carpeta processing, con el venv activado y EE_PROJECT cargada):
    python -m satag.buscar_imagenes ../data/lote-arroyo-cabral-01.geojson
    python -m satag.buscar_imagenes ../data/lote-arroyo-cabral-01.geojson --desde 2026-01-01 --hasta 2026-03-31
"""

import argparse
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import ee

from satag.conexion import FaltaConfiguracionError, inicializar_ee
from satag.lotes import LoteInvalidoError, a_geometria_ee, leer_anillo
from satag.sentinel2 import COLECCION_S2, imagenes_del_lote


def leer_argumentos() -> argparse.Namespace:
    hoy = date.today()
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("lote", type=Path, help="Ruta al GeoJSON del lote")
    parser.add_argument("--desde", type=date.fromisoformat, default=hoy - timedelta(days=90),
                        help="Fecha inicial AAAA-MM-DD (por defecto: hace 90 días)")
    parser.add_argument("--hasta", type=date.fromisoformat, default=hoy,
                        help="Fecha final AAAA-MM-DD, inclusive (por defecto: hoy)")
    return parser.parse_args()


def main() -> None:
    args = leer_argumentos()
    if args.desde > args.hasta:
        sys.exit("--desde no puede ser posterior a --hasta.")

    try:
        propiedades, anillo = leer_anillo(args.lote)
    except LoteInvalidoError as error:
        sys.exit(f"Lote inválido: {error}")

    try:
        inicializar_ee()
    except FaltaConfiguracionError as error:
        sys.exit(str(error))
    lote = a_geometria_ee(anillo)
    # filterDate excluye la fecha final, por eso se suma un día: así --hasta es inclusive.
    coleccion = imagenes_del_lote(lote, args.desde, args.hasta + timedelta(days=1))

    # aggregate_array junta una propiedad de todas las imágenes en una lista (del lado del servidor).
    # Se piden todas juntas en un único getInfo().
    datos = ee.Dictionary({
        "id": coleccion.aggregate_array("system:index"),
        "fecha_ms": coleccion.aggregate_array("system:time_start"),
        "nubes_pct": coleccion.aggregate_array("CLOUDY_PIXEL_PERCENTAGE"),
        "tile": coleccion.aggregate_array("MGRS_TILE"),
        "satelite": coleccion.aggregate_array("SPACECRAFT_NAME"),
    }).getInfo()

    cantidad = len(datos["id"])
    print(f"Lote: {propiedades.get('nombre', args.lote.name)}")
    print(f"Colección: {COLECCION_S2}  |  {args.desde} a {args.hasta}  |  {cantidad} imágenes")
    if cantidad == 0:
        return

    print()
    print(f"{'Fecha (UTC)':<17} {'Satélite':<12} {'Tile':<6} {'Nubes tile %':>12}  ID")
    for fecha_ms, satelite, tile, nubes, id_imagen in zip(
        datos["fecha_ms"], datos["satelite"], datos["tile"], datos["nubes_pct"], datos["id"]
    ):
        fecha = datetime.fromtimestamp(fecha_ms / 1000, tz=timezone.utc)
        print(f"{fecha:%Y-%m-%d %H:%M} {satelite:<12} {tile:<6} {nubes:>12.1f}  {id_imagen}")

    print()
    print("Ojo: 'Nubes tile %' es la nubosidad de toda la escena (~110 x 110 km), no la del lote.")


if __name__ == "__main__":
    main()
