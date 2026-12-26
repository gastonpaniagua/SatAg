"""Analiza el NDVI de un lote en una fecha: estadísticas y zonas anómalas en consola, y archivos en processing/output/.

Uso (desde la carpeta processing, con el venv activado y EE_PROJECT cargada):
    python -m satag.analizar_ndvi ../data/lote-arroyo-cabral-01.geojson --fecha 2026-11-09

Genera cuatro archivos:
    {lote}_{fecha}_ndvi.png            mapa con leyenda y zonas anómalas, para leer
    {lote}_{fecha}_ndvi_overlay.png    overlay de 1 píxel por píxel, para Leaflet
    {lote}_{fecha}_ndvi_overlay.json   límites del overlay en EPSG:4326
    {lote}_{fecha}_ndvi_zonas.geojson  zonas anómalas en EPSG:4326, para Leaflet
"""

import argparse
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from satag.analisis import SuperficieInsuficienteError, analizar_imagen
from satag.anomalias import MINIMO_ZONA_PIXELES, AnomaliasNdvi
from satag.conexion import FaltaConfiguracionError, inicializar_ee
from satag.estadisticas import EstadisticasNdvi
from satag.lotes import M2_POR_HA, LoteInvalidoError, leer_anillo
from satag.mapa import ESTILO_ZONA, Contorno, guardar_limites, guardar_mapa_con_leyenda, guardar_overlay
from satag.ndvi import NdviLote
from satag.nubes import SinCloudScoreError
from satag.poligonos import ZonaMedida, anillos_de_zona, guardar_zonas
from satag.sentinel2 import SinImagenError

# Este archivo está en processing/src/satag/: parents[2] es la carpeta processing.
CARPETA_SALIDA = Path(__file__).resolve().parents[2] / "output"
AVISO_NDVI = (
    "El NDVI muestra diferencias en la vegetación; no diagnostica su causa "
    "(enfermedad, plaga, nutrientes, agua u otra)."
)


@dataclass(frozen=True)
class RutasSalida:
    mapa: Path
    overlay: Path
    limites: Path
    zonas: Path


def rutas_de_salida(carpeta: Path, id_lote: str, fecha: date) -> RutasSalida:
    base = f"{id_lote}_{fecha.isoformat()}_ndvi"
    return RutasSalida(
        mapa=carpeta / f"{base}.png",
        overlay=carpeta / f"{base}_overlay.png",
        limites=carpeta / f"{base}_overlay.json",
        zonas=carpeta / f"{base}_zonas.geojson",
    )


def formatear_zonas(anomalias: AnomaliasNdvi, zonas: Sequence[ZonaMedida]) -> str:
    """Tabla de zonas anómalas, con el criterio usado. La numeración es la del mapa y la del GeoJSON."""
    minimo_ha = MINIMO_ZONA_PIXELES * 100 / M2_POR_HA  # cada píxel mide 10 x 10 m
    criterio = (
        f"más de {anomalias.umbral:.2f} de diferencia con la mediana del lote ({anomalias.mediana:.3f}), "
        f"desde {minimo_ha:.2f} ha"
    )
    if not zonas:
        return f"Zonas anómalas: ninguna ({criterio})"
    return "\n".join([
        f"Zonas anómalas: {len(zonas)} ({criterio})",
        "  N.º  Tipo        Superficie  NDVI medio",
        *(
            f"  {numero:>3}  {ESTILO_ZONA[z.tipo][2]:<10}  {z.superficie_ha:>7.2f} ha  {z.ndvi_medio:>10.3f}"
            for numero, z in enumerate(zonas, start=1)
        ),
    ])


def formatear_resumen(
    nombre_lote: str, ndvi: NdviLote, e: EstadisticasNdvi, texto_zonas: str, rutas: RutasSalida
) -> str:
    """Texto de la consola: de dónde sale cada número (imagen e ID) y qué se generó."""
    return "\n".join([
        f"Lote: {nombre_lote}",
        f"Imagen: {ndvi.id_imagen}  |  {ndvi.adquirida_utc:%Y-%m-%d %H:%M} UTC",
        f"Píxeles del lote: {e.pixeles_total}  |  válidos: {e.pixeles_validos} ({e.porcentaje_valido:.1f} %)",
        f"NDVI  media {e.media:.3f}  |  desvío {e.desvio:.3f}",
        f"      p10 {e.p10:.3f}  |  p50 {e.p50:.3f}  |  p90 {e.p90:.3f}",
        "",
        texto_zonas,
        "",
        f"Mapa:    {rutas.mapa}",
        f"Overlay: {rutas.overlay}",
        f"Límites: {rutas.limites}",
        f"Zonas:   {rutas.zonas}",
        "",
        AVISO_NDVI,
    ])


def analizar(ruta_lote: Path, fecha: date, carpeta_salida: Path) -> str:
    """Corre el análisis completo y devuelve el resumen. Earth Engine ya debe estar inicializado."""
    propiedades, anillo = leer_anillo(ruta_lote)
    analisis = analizar_imagen(anillo, fecha)
    ndvi, estadisticas, anomalias = analisis.ndvi, analisis.estadisticas, analisis.anomalias
    contornos = [Contorno(tipo, anillos_de_zona(z.pixeles)) for tipo, lista in analisis.zonas.items() for z in lista]

    nombre = propiedades.get("nombre", ruta_lote.stem)
    rutas = rutas_de_salida(carpeta_salida, propiedades.get("id", ruta_lote.stem), fecha)
    subtitulo = f"NDVI · {ndvi.adquirida_utc:%d/%m/%Y %H:%M} UTC · {ndvi.id_imagen}"
    guardar_mapa_con_leyenda(ndvi.valores, ndvi.dentro, rutas.mapa, nombre, subtitulo, contornos)
    guardar_overlay(ndvi.valores, ndvi.dentro, rutas.overlay)
    guardar_limites(analisis.limites, rutas.limites)
    datos_analisis = {
        "id_imagen": ndvi.id_imagen,
        "adquirida_utc": ndvi.adquirida_utc.isoformat(),
        "mediana_lote": round(anomalias.mediana, 3),
        "umbral": anomalias.umbral,
        "aviso": AVISO_NDVI,
    }
    guardar_zonas(analisis.medidas, datos_analisis, rutas.zonas)
    return formatear_resumen(nombre, ndvi, estadisticas, formatear_zonas(anomalias, analisis.medidas), rutas)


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
    except (FaltaConfiguracionError, SinImagenError, SinCloudScoreError, SuperficieInsuficienteError) as error:
        sys.exit(str(error))


if __name__ == "__main__":
    main()
