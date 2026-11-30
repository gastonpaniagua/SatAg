"""Valida un lote GeoJSON y muestra sus medidas calculadas por Earth Engine.

Uso (desde la carpeta processing, con el venv activado y EE_PROJECT cargada):
    python -m satag.inspeccionar_lote ../data/lote-arroyo-cabral-01.geojson
"""

import sys
from pathlib import Path

import ee

from satag.conexion import FaltaConfiguracionError, inicializar_ee
from satag.lotes import LoteInvalidoError, a_geometria_ee, leer_anillo

# Distancia para descartar el borde del lote: los píxeles de 10 m que tocan el límite
# mezclan cultivo con camino o alambrado (píxeles "mixtos").
BUFFER_INTERIOR_M = 10


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit("Uso: python -m satag.inspeccionar_lote <ruta-al-geojson>")
    ruta = Path(sys.argv[1])

    # 1) Validación local: no necesita conexión.
    try:
        propiedades, anillo = leer_anillo(ruta)
    except LoteInvalidoError as error:
        sys.exit(f"Lote inválido: {error}")
    print(f"Archivo OK: {ruta.name} ({len(anillo) - 1} vértices, anillo cerrado, sin cruces)")

    # 2) Medidas en el servidor. Se arma un solo diccionario y se pide con un único
    #    getInfo(), así hay un solo viaje de ida y vuelta a Earth Engine.
    try:
        inicializar_ee()
    except FaltaConfiguracionError as error:
        sys.exit(str(error))
    lote = a_geometria_ee(anillo)
    interior = lote.buffer(-BUFFER_INTERIOR_M, maxError=1)
    medidas = ee.Dictionary({
        "area_m2": lote.area(maxError=1),
        "perimetro_m": lote.perimeter(maxError=1),
        "centroide": lote.centroid(maxError=1).coordinates(),
        "area_interior_m2": interior.area(maxError=1),
    }).getInfo()

    lon, lat = medidas["centroide"]
    print(f"Lote: {propiedades.get('nombre', '(sin nombre)')}")
    print(f"  Superficie:  {medidas['area_m2'] / 10_000:.2f} ha")
    print(f"  Perímetro:   {medidas['perimetro_m']:.0f} m")
    print(f"  Centroide:   lat {lat:.5f}, lon {lon:.5f}")
    print(
        f"  Interior (sin {BUFFER_INTERIOR_M} m de borde): {medidas['area_interior_m2'] / 10_000:.2f} ha"
        f" ≈ {medidas['area_interior_m2'] / 100:.0f} píxeles Sentinel-2 de 10 m"
    )


if __name__ == "__main__":
    main()
