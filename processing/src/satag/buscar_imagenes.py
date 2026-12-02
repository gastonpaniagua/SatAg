"""Lista las imágenes Sentinel-2 disponibles para un lote en un rango de fechas.

Uso (desde la carpeta processing, con el venv activado y EE_PROJECT cargada):
    python -m satag.buscar_imagenes ../data/lote-arroyo-cabral-01.geojson
    python -m satag.buscar_imagenes ../data/lote-arroyo-cabral-01.geojson --desde 2026-01-01 --hasta 2026-03-31

La lógica (rango de fechas, filas y reporte) son funciones puras, testeables sin Earth Engine.
Solo main() lee el reloj y habla con el servidor.
"""

import argparse
import sys
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from satag.conexion import FaltaConfiguracionError, inicializar_ee
from satag.lotes import LoteInvalidoError, a_geometria_ee, leer_anillo
from satag.ndvi import BUFFER_INTERIOR_M
from satag.nubes import SIN_CLOUD_SCORE, UMBRAL_DESPEJADO
from satag.sentinel2 import COLECCION_S2, listar_imagenes

DIAS_POR_DEFECTO = 90
NOTA_NUBOSIDAD = "Ojo: 'Nubes tile %' es la nubosidad de toda la escena (~110 x 110 km), no la del lote."
NOTA_DESPEJADO = (
    f"'Lote desp. %' es la parte del interior del lote sin nubes ni sombras según Cloud Score+ "
    f"(cs_cdf >= {UMBRAL_DESPEJADO}). n/d = la imagen todavía no tiene Cloud Score+."
)


class RangoInvalidoError(ValueError):
    """El rango de fechas pedido no es válido."""


@dataclass(frozen=True)
class FilaImagen:
    """Una imagen del listado, con la fecha ya convertida a datetime en UTC."""

    adquirida_utc: datetime
    satelite: str
    tile: str
    nubes_escena_pct: float
    id: str
    despejado_lote_pct: float | None = None  # None = sin Cloud Score+ (o no se calculó)


def resolver_rango(desde: date | None, hasta: date | None, hoy: date) -> tuple[date, date]:
    """Completa el rango con los valores por defecto y lo valida.

    'hoy' se recibe como parámetro (no se lee el reloj acá) para que los tests sean deterministas.
    Sin hasta: hoy. Sin desde: DIAS_POR_DEFECTO días antes de hasta. Ambas fechas son inclusive.
    """
    hasta = hasta or hoy
    desde = desde or hasta - timedelta(days=DIAS_POR_DEFECTO)
    if desde > hasta:
        raise RangoInvalidoError(f"--desde ({desde}) no puede ser posterior a --hasta ({hasta}).")
    return desde, hasta


def armar_filas(datos: dict[str, list]) -> list[FilaImagen]:
    """Convierte las listas paralelas de Earth Engine en una fila por imagen.

    system:time_start viene en milisegundos desde 1970 en UTC (como System.currentTimeMillis en Java).
    """
    # El servidor manda SIN_CLOUD_SCORE (-1) cuando la imagen no tiene Cloud Score+: acá pasa a None.
    despejados = datos.get("despejado_pct", [None] * len(datos["id"]))
    return [
        FilaImagen(
            adquirida_utc=datetime.fromtimestamp(fecha_ms / 1000, tz=timezone.utc),
            satelite=satelite,
            tile=tile,
            nubes_escena_pct=float(nubes),
            id=id_imagen,
            despejado_lote_pct=None if despejado in (None, SIN_CLOUD_SCORE) else float(despejado),
        )
        for id_imagen, fecha_ms, nubes, tile, satelite, despejado in zip(
            datos["id"], datos["fecha_ms"], datos["nubes_pct"], datos["tile"], datos["satelite"], despejados,
            strict=True,
        )
    ]


def _porcentaje_o_nd(valor: float | None) -> str:
    return "n/d" if valor is None else f"{valor:.1f}"


def formatear_reporte(nombre_lote: str, desde: date, hasta: date, filas: list[FilaImagen]) -> str:
    """Arma el texto que se muestra en la consola."""
    lineas = [
        f"Lote: {nombre_lote}",
        f"Colección: {COLECCION_S2}  |  {desde} a {hasta} (UTC)  |  {len(filas)} imágenes",
    ]
    if filas:
        lineas += ["", f"{'Fecha (UTC)':<17} {'Satélite':<12} {'Tile':<6} {'Nubes tile %':>12} {'Lote desp. %':>12}  ID"]
        lineas += [
            f"{f.adquirida_utc:%Y-%m-%d %H:%M} {f.satelite:<12} {f.tile:<6} {f.nubes_escena_pct:>12.1f}"
            f" {_porcentaje_o_nd(f.despejado_lote_pct):>12}  {f.id}"
            for f in filas
        ]
        lineas += ["", NOTA_NUBOSIDAD, NOTA_DESPEJADO]
    return "\n".join(lineas)


def leer_argumentos() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("lote", type=Path, help="Ruta al GeoJSON del lote")
    parser.add_argument("--desde", type=date.fromisoformat,
                        help=f"Fecha inicial AAAA-MM-DD, UTC (por defecto: {DIAS_POR_DEFECTO} días antes de --hasta)")
    parser.add_argument("--hasta", type=date.fromisoformat,
                        help="Fecha final AAAA-MM-DD, UTC, inclusive (por defecto: hoy en UTC)")
    return parser.parse_args()


def main() -> None:
    args = leer_argumentos()
    # Único lugar que lee el reloj. Se usa la fecha UTC porque las fechas de Sentinel-2 están en UTC.
    hoy_utc = datetime.now(timezone.utc).date()
    try:
        desde, hasta = resolver_rango(args.desde, args.hasta, hoy_utc)
        propiedades, anillo = leer_anillo(args.lote)
        inicializar_ee()
    except LoteInvalidoError as error:
        sys.exit(f"Lote inválido: {error}")
    except (RangoInvalidoError, FaltaConfiguracionError) as error:
        sys.exit(str(error))

    lote = a_geometria_ee(anillo)
    interior = lote.buffer(-BUFFER_INTERIOR_M, maxError=1)
    filas = armar_filas(listar_imagenes(lote, desde, hasta, interior=interior))
    print(formatear_reporte(propiedades.get("nombre", args.lote.name), desde, hasta, filas))


if __name__ == "__main__":
    main()
