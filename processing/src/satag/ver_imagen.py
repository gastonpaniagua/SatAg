"""Genera una imagen en color real (RGB) de un lote para una fecha y la guarda como PNG.

Uso (desde la carpeta processing, con el venv activado y EE_PROJECT cargada):
    python -m satag.ver_imagen ../data/lote-arroyo-cabral-01.geojson --fecha 2026-11-09

El PNG se guarda en processing/output/ (ignorada por git: se puede regenerar).
"""

import argparse
import sys
import urllib.request
from datetime import date, timedelta
from pathlib import Path

import ee

from satag.conexion import FaltaConfiguracionError, inicializar_ee
from satag.lotes import LoteInvalidoError, a_geometria_ee, leer_anillo
from satag.sentinel2 import imagenes_del_lote

# Este archivo está en processing/src/satag/: parents[2] es la carpeta processing.
CARPETA_SALIDA = Path(__file__).resolve().parents[2] / "output"

# Bandas de Sentinel-2 para color real: B4 = rojo, B3 = verde, B2 = azul (resolución 10 m).
BANDAS_RGB = ["B4", "B3", "B2"]
# Los valores de reflectancia vienen escalados x 10.000 (3000 = 30 % de la luz reflejada).
# Un campo con vegetación rara vez supera el 30 % en el visible: estirar 0–3000 da buen contraste.
VIS_RGB = {"bands": BANDAS_RGB, "min": 0, "max": 3000, "gamma": 1.2}
COLOR_BORDE = "FFFF00"  # amarillo, se distingue bien sobre verdes y marrones


def leer_argumentos() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("lote", type=Path, help="Ruta al GeoJSON del lote")
    parser.add_argument("--fecha", type=date.fromisoformat, required=True, help="Fecha de la imagen AAAA-MM-DD")
    parser.add_argument("--margen", type=int, default=300,
                        help="Metros de contexto alrededor del lote (por defecto: 300)")
    parser.add_argument("--ancho", type=int, default=800, help="Ancho del PNG en píxeles (por defecto: 800)")
    return parser.parse_args()


def main() -> None:
    args = leer_argumentos()
    try:
        propiedades, anillo = leer_anillo(args.lote)
    except LoteInvalidoError as error:
        sys.exit(f"Lote inválido: {error}")

    try:
        inicializar_ee()
    except FaltaConfiguracionError as error:
        sys.exit(str(error))
    lote = a_geometria_ee(anillo)

    # Imágenes de ese día; con un solo tile y una sola órbita hay como mucho una.
    # Un único getInfo trae los IDs: si la lista está vacía no hay imagen, y si no, ya tenemos el ID.
    coleccion = imagenes_del_lote(lote, args.fecha, args.fecha + timedelta(days=1))
    ids = coleccion.aggregate_array("system:index").getInfo()
    if not ids:
        sys.exit(f"No hay imagen Sentinel-2 del lote el {args.fecha}. Probá satag.buscar_imagenes para ver fechas.")
    imagen = ee.Image(coleccion.first())

    # Color real de la escena + el borde del lote pintado encima.
    # paint() "dibuja" la geometría sobre una imagen vacía: valor 1 en el contorno de 2 píxeles de ancho.
    rgb = imagen.visualize(**VIS_RGB)
    borde = ee.Image().byte().paint(ee.FeatureCollection([ee.Feature(lote)]), 1, 2)
    composicion = rgb.blend(borde.visualize(palette=[COLOR_BORDE]))

    # Recorte: rectángulo que envuelve al lote más un margen, para ver el contexto (caminos, vecinos).
    region = lote.buffer(args.margen, maxError=1).bounds(maxError=1)

    # getThumbURL le pide a Earth Engine que renderice el PNG en sus servidores y devuelve una URL temporal.
    url = composicion.getThumbURL({"region": region, "dimensions": args.ancho, "format": "png"})

    CARPETA_SALIDA.mkdir(exist_ok=True)
    id_lote = propiedades.get("id", args.lote.stem)
    destino = CARPETA_SALIDA / f"{id_lote}_{args.fecha}_rgb.png"
    with urllib.request.urlopen(url, timeout=60) as respuesta:
        destino.write_bytes(respuesta.read())

    print(f"Imagen: {ids[0]}")
    print(f"Guardada en: {destino}")


if __name__ == "__main__":
    main()
