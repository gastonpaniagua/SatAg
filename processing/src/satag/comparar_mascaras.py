"""Compara, para un lote y varias fechas, la máscara de Cloud Score+ con la de SCL (HU-07 CA5).

Uso (desde la carpeta processing, con el venv activado y EE_PROJECT cargada):
    python -m satag.comparar_mascaras ../data/lote-arroyo-cabral-01.geojson --fechas 2026-11-09 2026-10-12 2026-09-10
    python -m satag.comparar_mascaras ../data/lote-arroyo-cabral-01.geojson --fechas 2026-09-10 --umbral 0.5

SCL es de 20 m: al llevarla a la grilla de 10 m, cada píxel de SCL cubre 4 píxeles de la comparación.
"""

import argparse
import sys
from collections.abc import Sequence
from datetime import date
from pathlib import Path

import ee

from satag.conexion import FaltaConfiguracionError, inicializar_ee
from satag.lotes import LoteInvalidoError, a_geometria_ee, leer_anillo
from satag.ndvi import bajar_pixeles, preparar_imagen_del_lote
from satag.nubes import (
    UMBRAL_DESPEJADO,
    ComparacionMascaras,
    SinCloudScoreError,
    comparar_mascaras,
    despejado_cloud_score,
    despejado_scl,
)
from satag.sentinel2 import SinImagenError


def comparar_en_fecha(lote: ee.Geometry, fecha: date, umbral: float = UMBRAL_DESPEJADO) -> ComparacionMascaras:
    """Baja las dos máscaras en la grilla nativa del lote y las compara."""
    preparada = preparar_imagen_del_lote(lote, fecha)
    dentro = ee.Image(0).byte().paint(ee.FeatureCollection([ee.Feature(preparada.interior)]), 1)
    expresion = ee.Image.cat(
        dentro.rename("dentro"),
        # unmask(0): sin dato de la máscara cuenta como "no despejado" (mismo criterio que el NDVI).
        despejado_cloud_score(preparada.id_imagen, umbral).unmask(0).toByte().rename("cloud_score"),
        despejado_scl(preparada.imagen).unmask(0).toByte().rename("scl"),
    )
    pixeles = bajar_pixeles(expresion, preparada.ventana)
    return comparar_mascaras(pixeles["dentro"], pixeles["cloud_score"], pixeles["scl"])


def formatear_fila(fecha: date, c: ComparacionMascaras) -> str:
    return (
        f"{fecha}  {c.porcentaje(c.despejado_cloud_score):>9.1f}  {c.porcentaje(c.despejado_scl):>9.1f}"
        f"  {c.porcentaje(c.coinciden):>9.1f}  {c.porcentaje(c.solo_cloud_score):>9.1f}  {c.porcentaje(c.solo_scl):>9.1f}"
    )


ENCABEZADO = "Fecha        CS+ desp.  SCL desp.  Coinciden  Solo CS+   Solo SCL   (% del lote)"


def leer_argumentos(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("lote", type=Path, help="Ruta al GeoJSON del lote")
    parser.add_argument("--fechas", type=date.fromisoformat, nargs="+", required=True, help="Fechas AAAA-MM-DD (UTC)")
    parser.add_argument("--umbral", type=float, default=UMBRAL_DESPEJADO,
                        help=f"Umbral de cs_cdf para Cloud Score+ (por defecto: {UMBRAL_DESPEJADO})")
    return parser.parse_args(argv)


def main() -> None:
    args = leer_argumentos()
    try:
        _, anillo = leer_anillo(args.lote)
        inicializar_ee()
    except LoteInvalidoError as error:
        sys.exit(f"Lote inválido: {error}")
    except FaltaConfiguracionError as error:
        sys.exit(str(error))

    lote = a_geometria_ee(anillo)
    print(f"Umbral Cloud Score+ (cs_cdf): {args.umbral}  |  SCL: clases 3, 8, 9 y 10 = nube o sombra")
    print(ENCABEZADO)
    for fecha in args.fechas:
        try:
            print(formatear_fila(fecha, comparar_en_fecha(lote, fecha, args.umbral)))
        except (SinImagenError, SinCloudScoreError) as error:
            print(f"{fecha}  {error}")


if __name__ == "__main__":
    main()
