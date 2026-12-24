"""Compara el NDVI de un lote entre dos fechas: números en consola y mapa de diferencias en processing/output/.

Uso (desde la carpeta processing, con el venv activado y EE_PROJECT cargada):
    python -m satag.comparar_fechas ../data/lote-arroyo-cabral-01.geojson --inicial 2026-09-02 --final 2026-09-22

Genera {lote}_{inicial}_{final}_diferencia.png
"""

import argparse
import sys
from collections.abc import Sequence
from datetime import date
from pathlib import Path

import numpy as np

from satag.analisis import SuperficieInsuficienteError, verificar_superficie_valida
from satag.analizar_ndvi import AVISO_NDVI, CARPETA_SALIDA
from satag.conexion import FaltaConfiguracionError, inicializar_ee
from satag.diferencia import DiferenciaNdvi, FechasNoComparablesError, calcular_diferencia
from satag.estadisticas import MINIMO_VALIDO_PCT, EstadisticasNdvi, calcular_estadisticas
from satag.lotes import LoteInvalidoError, a_geometria_ee, leer_anillo
from satag.mapa import guardar_mapa_diferencia
from satag.ndvi import ndvi_del_lote
from satag.nubes import SinCloudScoreError
from satag.sentinel2 import SinImagenError


def verificar_superficie_comparable(estadisticas: EstadisticasNdvi) -> None:
    """Cada fecha puede llegar al mínimo por su cuenta, pero con nubes en lugares distintos."""
    if estadisticas.porcentaje_valido < MINIMO_VALIDO_PCT:
        raise SuperficieInsuficienteError(
            f"Solo el {estadisticas.porcentaje_valido:.1f} % del lote tiene dato en las dos fechas "
            f"(mínimo: {MINIMO_VALIDO_PCT:.0f} %). No se comparan."
        )


def formatear_comparacion(nombre_lote: str, d: DiferenciaNdvi, e: EstadisticasNdvi, ruta: Path) -> str:
    """Texto de la consola. Los dos NDVI medios usan los mismos píxeles: su resta es el cambio medio."""
    comunes = ~np.isnan(d.valores)
    media_inicial, media_final = (float(n.valores[comunes].astype(np.float64).mean()) for n in (d.inicial, d.final))
    return "\n".join([
        f"Lote: {nombre_lote}",
        f"Inicial: {d.inicial.adquirida_utc:%Y-%m-%d %H:%M} UTC  |  {d.inicial.id_imagen}",
        f"Final:   {d.final.adquirida_utc:%Y-%m-%d %H:%M} UTC  |  {d.final.id_imagen}",
        f"Píxeles con dato en las dos fechas: {e.pixeles_validos} de {e.pixeles_total} ({e.porcentaje_valido:.1f} %)",
        f"NDVI medio: {media_inicial:.3f} → {media_final:.3f}",
        f"Cambio:  media {e.media:+.3f}  |  p10 {e.p10:+.3f}  |  p50 {e.p50:+.3f}  |  p90 {e.p90:+.3f}",
        "",
        f"Mapa: {ruta}",
        "",
        AVISO_NDVI,
    ])


def comparar(ruta_lote: Path, fecha_inicial: date, fecha_final: date, carpeta_salida: Path) -> str:
    """Compara las dos fechas y devuelve el resumen. Earth Engine ya debe estar inicializado."""
    if fecha_inicial >= fecha_final:  # se controla antes de consultar Earth Engine
        raise FechasNoComparablesError(f"--inicial ({fecha_inicial}) tiene que ser anterior a --final ({fecha_final}).")
    propiedades, anillo = leer_anillo(ruta_lote)
    lote = a_geometria_ee(anillo)
    analisis = []
    for fecha in (fecha_inicial, fecha_final):
        ndvi = ndvi_del_lote(lote, fecha)
        verificar_superficie_valida(calcular_estadisticas(ndvi.valores, ndvi.dentro), fecha)
        analisis.append(ndvi)

    diferencia = calcular_diferencia(*analisis)
    estadisticas = calcular_estadisticas(diferencia.valores, diferencia.dentro)
    verificar_superficie_comparable(estadisticas)

    nombre = propiedades.get("nombre", ruta_lote.stem)
    ruta = carpeta_salida / f"{propiedades.get('id', ruta_lote.stem)}_{fecha_inicial}_{fecha_final}_diferencia.png"
    subtitulo = f"Cambio de NDVI · {fecha_inicial:%d/%m/%Y} a {fecha_final:%d/%m/%Y}"
    guardar_mapa_diferencia(diferencia.valores, diferencia.dentro, ruta, nombre, subtitulo)
    return formatear_comparacion(nombre, diferencia, estadisticas, ruta)


def leer_argumentos(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("lote", type=Path, help="Ruta al GeoJSON del lote")
    parser.add_argument("--inicial", type=date.fromisoformat, required=True, help="Primera fecha AAAA-MM-DD (UTC)")
    parser.add_argument("--final", type=date.fromisoformat, required=True, help="Segunda fecha AAAA-MM-DD (UTC)")
    return parser.parse_args(argv)


def main() -> None:
    args = leer_argumentos()
    try:
        inicializar_ee()
        print(comparar(args.lote, args.inicial, args.final, CARPETA_SALIDA))
    except LoteInvalidoError as error:
        sys.exit(f"Lote inválido: {error}")
    except (
        FaltaConfiguracionError, FechasNoComparablesError, SinImagenError, SinCloudScoreError, SuperficieInsuficienteError,
    ) as error:
        sys.exit(str(error))


if __name__ == "__main__":
    main()
