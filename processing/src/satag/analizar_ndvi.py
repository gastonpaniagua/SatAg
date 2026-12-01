"""Analiza el NDVI de un lote en una fecha: estadísticas en consola y mapas en processing/output/.

Uso (desde la carpeta processing, con el venv activado y EE_PROJECT cargada):
    python -m satag.analizar_ndvi ../data/lote-arroyo-cabral-01.geojson --fecha 2026-11-09

Genera tres archivos:
    {lote}_{fecha}_ndvi.png            mapa con leyenda, para leer
    {lote}_{fecha}_ndvi_overlay.png    overlay de 1 píxel por píxel, para Leaflet
    {lote}_{fecha}_ndvi_overlay.json   límites del overlay en EPSG:4326
"""

import argparse
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from satag.conexion import FaltaConfiguracionError, inicializar_ee
from satag.estadisticas import EstadisticasNdvi, calcular_estadisticas
from satag.lotes import LoteInvalidoError, a_geometria_ee, leer_anillo
from satag.mapa import guardar_limites, guardar_mapa_con_leyenda, guardar_overlay, limites_geograficos
from satag.ndvi import NdviLote, ndvi_del_lote
from satag.sentinel2 import SinImagenError

# Este archivo está en processing/src/satag/: parents[2] es la carpeta processing.
CARPETA_SALIDA = Path(__file__).resolve().parents[2] / "output"
AVISO_NDVI = (
    "El NDVI muestra diferencias en la vegetación; no diagnostica su causa "
    "(enfermedad, plaga, nutrientes, agua u otra)."
)


class SinPixelesValidosError(RuntimeError):
    """La imagen no tiene ningún píxel válido dentro del lote."""


@dataclass(frozen=True)
class RutasSalida:
    mapa: Path
    overlay: Path
    limites: Path


def rutas_de_salida(carpeta: Path, id_lote: str, fecha: date) -> RutasSalida:
    base = f"{id_lote}_{fecha.isoformat()}_ndvi"
    return RutasSalida(
        mapa=carpeta / f"{base}.png",
        overlay=carpeta / f"{base}_overlay.png",
        limites=carpeta / f"{base}_overlay.json",
    )


def verificar_que_hay_datos(estadisticas: EstadisticasNdvi, fecha: date) -> None:
    """Corta el análisis si ningún píxel del lote tiene dato (por ejemplo, lote tapado por nubes)."""
    if estadisticas.pixeles_validos == 0:
        raise SinPixelesValidosError(f"La imagen del {fecha} no tiene píxeles válidos dentro del lote.")


def formatear_resumen(nombre_lote: str, ndvi: NdviLote, e: EstadisticasNdvi, rutas: RutasSalida) -> str:
    """Texto de la consola: de dónde sale cada número (imagen e ID) y qué se generó."""
    return "\n".join([
        f"Lote: {nombre_lote}",
        f"Imagen: {ndvi.id_imagen}  |  {ndvi.adquirida_utc:%Y-%m-%d %H:%M} UTC",
        f"Píxeles del lote: {e.pixeles_total}  |  válidos: {e.pixeles_validos} ({e.porcentaje_valido:.1f} %)",
        f"NDVI  media {e.media:.3f}  |  desvío {e.desvio:.3f}",
        f"      p10 {e.p10:.3f}  |  p50 {e.p50:.3f}  |  p90 {e.p90:.3f}",
        "",
        f"Mapa:    {rutas.mapa}",
        f"Overlay: {rutas.overlay}",
        f"Límites: {rutas.limites}",
        "",
        AVISO_NDVI,
    ])


def analizar(ruta_lote: Path, fecha: date, carpeta_salida: Path) -> str:
    """Corre el análisis completo y devuelve el resumen. Earth Engine ya debe estar inicializado."""
    propiedades, anillo = leer_anillo(ruta_lote)
    ndvi = ndvi_del_lote(a_geometria_ee(anillo), fecha)
    estadisticas = calcular_estadisticas(ndvi.valores, ndvi.dentro)
    verificar_que_hay_datos(estadisticas, fecha)

    nombre = propiedades.get("nombre", ruta_lote.stem)
    rutas = rutas_de_salida(carpeta_salida, propiedades.get("id", ruta_lote.stem), fecha)
    subtitulo = f"NDVI · {ndvi.adquirida_utc:%d/%m/%Y %H:%M} UTC · {ndvi.id_imagen}"
    guardar_mapa_con_leyenda(ndvi.valores, rutas.mapa, nombre, subtitulo)
    guardar_overlay(ndvi.valores, rutas.overlay)
    guardar_limites(limites_geograficos(ndvi.ventana), rutas.limites)
    return formatear_resumen(nombre, ndvi, estadisticas, rutas)


def leer_argumentos(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("lote", type=Path, help="Ruta al GeoJSON del lote")
    parser.add_argument("--fecha", type=date.fromisoformat, required=True, help="Fecha de la imagen AAAA-MM-DD (UTC)")
    return parser.parse_args(argv)


def main() -> None:
    args = leer_argumentos()
    try:
        inicializar_ee()
        print(analizar(args.lote, args.fecha, CARPETA_SALIDA))
    except LoteInvalidoError as error:
        sys.exit(f"Lote inválido: {error}")
    except (FaltaConfiguracionError, SinImagenError, SinPixelesValidosError) as error:
        sys.exit(str(error))


if __name__ == "__main__":
    main()
