"""Genera una imagen en color real (RGB) de un lote para una fecha y la guarda como PNG.

Uso (desde la carpeta processing, con el venv activado y EE_PROJECT cargada):
    python -m satag.ver_imagen ../data/lote-arroyo-cabral-01.geojson --fecha 2026-11-09

El PNG se guarda en processing/output/ (ignorada por git: se puede regenerar).
"""

import argparse
import sys
import urllib.request
from collections.abc import Sequence
from datetime import date
from pathlib import Path

import ee

from satag.conexion import FaltaConfiguracionError, inicializar_ee
from satag.lotes import LoteInvalidoError, a_geometria_ee, leer_anillo
from satag.nubes import despejado_cloud_score, despejado_scl
from satag.sentinel2 import SinImagenError, fin_exclusivo, imagenes_del_lote

# Este archivo está en processing/src/satag/: parents[2] es la carpeta processing.
CARPETA_SALIDA = Path(__file__).resolve().parents[2] / "output"

# Bandas de Sentinel-2 para color real: B4 = rojo, B3 = verde, B2 = azul (resolución 10 m).
BANDAS_RGB = ["B4", "B3", "B2"]
# Los valores de reflectancia vienen escalados x 10.000 (3000 = 30 % de la luz reflejada).
# Un campo con vegetación rara vez supera el 30 % en el visible: estirar 0–3000 da buen contraste.
VIS_RGB = {"bands": BANDAS_RGB, "min": 0, "max": 3000, "gamma": 1.2}
COLOR_BORDE = "FFFF00"  # amarillo, se distingue bien sobre verdes y marrones
MASCARAS = ("cloud-score", "scl")
COLOR_MASCARA = "FF00FF"  # magenta: no se confunde con verdes, marrones, blancos de nubes ni el amarillo del borde
OPACIDAD_MASCARA = 0.55  # se sigue viendo la foto debajo
MARGEN_POR_DEFECTO_M = 300
LADO_POR_DEFECTO_PX = 800


def nombre_archivo(id_lote: str, fecha: date, mascara: str | None = None) -> str:
    """Nombre del PNG: {lote}_{fecha}_rgb.png (CA5), o {lote}_{fecha}_rgb_{mascara}.png si resalta una máscara."""
    sufijo = f"_{mascara}" if mascara else ""
    return f"{id_lote}_{fecha.isoformat()}_rgb{sufijo}.png"


def leer_argumentos(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """Lee la línea de comandos. argv permite pasar argumentos desde un test (None = los reales)."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("lote", type=Path, help="Ruta al GeoJSON del lote")
    parser.add_argument("--fecha", type=date.fromisoformat, required=True, help="Fecha de la imagen AAAA-MM-DD (UTC)")
    parser.add_argument("--margen", type=int, default=MARGEN_POR_DEFECTO_M,
                        help=f"Metros de contexto alrededor del lote (por defecto: {MARGEN_POR_DEFECTO_M})")
    parser.add_argument("--lado", type=int, default=LADO_POR_DEFECTO_PX,
                        help=f"Lado mayor del PNG en píxeles (por defecto: {LADO_POR_DEFECTO_PX})")
    parser.add_argument("--mascara", choices=MASCARAS,
                        help="Resalta en magenta lo que esa máscara marca como nube o sombra")
    return parser.parse_args(argv)


def generar_imagen_rgb(
    lote: ee.Geometry,
    fecha: date,
    destino: Path,
    margen_m: int = MARGEN_POR_DEFECTO_M,
    lado_px: int = LADO_POR_DEFECTO_PX,
    mascara: str | None = None,
) -> str:
    """Genera el PNG en color real del lote con su borde y devuelve el ID de la imagen usada.

    Si no hay imagen esa fecha, lanza SinImagenError sin crear ningún archivo (CA4).
    Con mascara ("cloud-score" o "scl"), pinta en magenta semitransparente lo que esa máscara
    marca como nube o sombra: sirve para validarla a ojo contra la foto (HU-07 CA4).
    """
    # Imágenes de ese día; con un solo tile y una sola órbita hay como mucho una.
    # Un único getInfo trae los IDs: si la lista está vacía no hay imagen, y si no, ya tenemos el ID.
    coleccion = imagenes_del_lote(lote, fecha, fin_exclusivo(fecha))
    ids = coleccion.aggregate_array("system:index").getInfo()
    if not ids:
        raise SinImagenError(f"No hay imagen Sentinel-2 del lote el {fecha}. Probá satag.buscar_imagenes para ver fechas.")
    imagen = ee.Image(coleccion.first())

    # Color real de la escena + el borde del lote pintado encima.
    # paint() "dibuja" la geometría sobre una imagen vacía: valor 1 en el contorno de 2 píxeles de ancho.
    rgb = imagen.visualize(**VIS_RGB)
    borde = ee.Image().byte().paint(ee.FeatureCollection([ee.Feature(lote)]), 1, 2)
    composicion = rgb
    if mascara:
        despejado = despejado_cloud_score(ids[0]) if mascara == "cloud-score" else despejado_scl(imagen)
        tapado = despejado.Not().selfMask()  # selfMask: solo quedan visibles los píxeles tapados
        composicion = composicion.blend(tapado.visualize(palette=[COLOR_MASCARA], opacity=OPACIDAD_MASCARA))
    composicion = composicion.blend(borde.visualize(palette=[COLOR_BORDE]))

    # Recorte: rectángulo que envuelve al lote más un margen, para ver el contexto (caminos, vecinos).
    region = lote.buffer(margen_m, maxError=1).bounds(maxError=1)

    # getThumbURL: Earth Engine renderiza el PNG en sus servidores y devuelve una URL temporal.
    # Con un solo número en "dimensions", ese número es el lado MAYOR; el otro se calcula proporcional.
    url = composicion.getThumbURL({"region": region, "dimensions": lado_px, "format": "png"})

    # Se descarga completo en memoria y recién después se escribe: si falla la descarga, no queda un archivo a medias.
    with urllib.request.urlopen(url, timeout=60) as respuesta:
        contenido = respuesta.read()
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(contenido)
    return ids[0]


def main() -> None:
    args = leer_argumentos()
    try:
        propiedades, anillo = leer_anillo(args.lote)
        inicializar_ee()
    except LoteInvalidoError as error:
        sys.exit(f"Lote inválido: {error}")
    except FaltaConfiguracionError as error:
        sys.exit(str(error))

    destino = CARPETA_SALIDA / nombre_archivo(propiedades.get("id", args.lote.stem), args.fecha, args.mascara)
    try:
        id_imagen = generar_imagen_rgb(
            a_geometria_ee(anillo), args.fecha, destino, args.margen, args.lado, args.mascara
        )
    except SinImagenError as error:
        sys.exit(str(error))

    print(f"Imagen: {id_imagen}")
    print(f"Guardada en: {destino}")


if __name__ == "__main__":
    main()
