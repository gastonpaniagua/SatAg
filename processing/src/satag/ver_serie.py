"""Muestra cómo cambió el NDVI medio de un lote entre dos fechas: tabla en consola, gráfico y CSV.

Uso (desde la carpeta processing, con el venv activado y EE_PROJECT cargada):
    python -m satag.ver_serie ../data/lote-arroyo-cabral-01.geojson
    python -m satag.ver_serie ../data/lote-arroyo-cabral-01.geojson --desde 2026-09-01 --hasta 2026-11-30

Genera dos archivos en processing/output/:
    {lote}_{desde}_{hasta}_serie.png  gráfico (solo si hay imágenes útiles)
    {lote}_{desde}_{hasta}_serie.csv  todas las imágenes, con una columna que dice si se usó
"""

import argparse
import csv
import sys
from collections.abc import Sequence
from datetime import date, datetime, timezone
from pathlib import Path

from satag.analizar_ndvi import AVISO_NDVI, CARPETA_SALIDA
from satag.buscar_imagenes import DIAS_POR_DEFECTO, RangoInvalidoError, resolver_rango
from satag.conexion import FaltaConfiguracionError, inicializar_ee
from satag.estadisticas import MINIMO_VALIDO_PCT
from satag.grafico import guardar_grafico
from satag.lotes import LoteInvalidoError, a_geometria_ee, leer_anillo
from satag.serie import PuntoSerie, puntos_utiles, serie_ndvi

COLUMNAS_CSV = (
    "adquirida_utc", "id_imagen", "ndvi_medio", "porcentaje_valido", "pixeles_validos", "pixeles_total", "utilizada"
)


def formatear_serie(nombre_lote: str, desde: date, hasta: date, serie: Sequence[PuntoSerie]) -> str:
    """Tabla de la consola: solo las imágenes útiles, y cuántas quedaron afuera y por qué."""
    utiles = puntos_utiles(serie)
    sin_mascara = sum(not p.tiene_cloud_score for p in serie)
    lineas = [
        f"Lote: {nombre_lote}",
        f"{desde} a {hasta} (UTC)  |  {len(serie)} imágenes  |  útiles: {len(utiles)} "
        f"(al menos {MINIMO_VALIDO_PCT:.0f} % del lote sin nubes ni sombras)",
    ]
    if sin_mascara:
        lineas.append(f"{sin_mascara} sin Cloud Score+ todavía: no se usan sin máscara de nubes.")
    if utiles:
        lineas += ["", f"{'Fecha (UTC)':<17} {'NDVI medio':>10} {'Lote desp. %':>12}  ID"]
        lineas += [
            f"{p.adquirida_utc:%Y-%m-%d %H:%M}  {p.ndvi_medio:>10.3f} {p.porcentaje_valido:>12.1f}  {p.id_imagen}"
            for p in utiles
        ]
    return "\n".join(lineas)


def guardar_csv(serie: Sequence[PuntoSerie], ruta: Path) -> None:
    """Todas las imágenes, también las descartadas: así se puede revisar por qué falta una fecha."""
    utiles = set(puntos_utiles(serie))
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with ruta.open("w", newline="", encoding="utf-8") as archivo:
        escritor = csv.writer(archivo)
        escritor.writerow(COLUMNAS_CSV)
        for p in serie:
            escritor.writerow([
                p.adquirida_utc.isoformat(timespec="seconds"),
                p.id_imagen,
                "" if p.ndvi_medio is None else f"{p.ndvi_medio:.4f}",
                f"{p.porcentaje_valido:.1f}",
                p.pixeles_validos,
                p.pixeles_total,
                "si" if p in utiles else "no",
            ])


def generar_serie(ruta_lote: Path, desde: date, hasta: date, carpeta_salida: Path) -> str:
    """Calcula la serie, guarda los archivos y devuelve el texto. Earth Engine ya debe estar inicializado."""
    propiedades, anillo = leer_anillo(ruta_lote)
    nombre = propiedades.get("nombre", ruta_lote.stem)
    serie = serie_ndvi(a_geometria_ee(anillo), desde, hasta)
    texto = formatear_serie(nombre, desde, hasta, serie)
    if not serie:
        return texto

    base = f"{propiedades.get('id', ruta_lote.stem)}_{desde}_{hasta}_serie"
    archivos = []
    utiles = puntos_utiles(serie)
    if utiles:
        ruta_grafico = carpeta_salida / f"{base}.png"
        descartadas = [p for p in serie if p not in utiles]
        titulo = f"{nombre}\nNDVI medio por fecha · {desde:%d/%m/%Y} a {hasta:%d/%m/%Y} (UTC)"
        guardar_grafico(utiles, descartadas, desde, hasta, titulo, ruta_grafico)
        archivos.append(f"Gráfico: {ruta_grafico}")
    ruta_csv = carpeta_salida / f"{base}.csv"
    guardar_csv(serie, ruta_csv)
    archivos.append(f"CSV:     {ruta_csv}")
    return "\n".join([texto, "", *archivos, "", AVISO_NDVI])


def leer_argumentos(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("lote", type=Path, help="Ruta al GeoJSON del lote")
    parser.add_argument("--desde", type=date.fromisoformat,
                        help=f"Fecha inicial AAAA-MM-DD, UTC (por defecto: {DIAS_POR_DEFECTO} días antes de --hasta)")
    parser.add_argument("--hasta", type=date.fromisoformat,
                        help="Fecha final AAAA-MM-DD, UTC, inclusive (por defecto: hoy en UTC)")
    return parser.parse_args(argv)


def main() -> None:
    args = leer_argumentos()
    hoy_utc = datetime.now(timezone.utc).date()  # único lugar que lee el reloj
    try:
        desde, hasta = resolver_rango(args.desde, args.hasta, hoy_utc)
        inicializar_ee()
        print(generar_serie(args.lote, desde, hasta, CARPETA_SALIDA))
    except LoteInvalidoError as error:
        sys.exit(f"Lote inválido: {error}")
    except (RangoInvalidoError, FaltaConfiguracionError) as error:
        sys.exit(str(error))


if __name__ == "__main__":
    main()
