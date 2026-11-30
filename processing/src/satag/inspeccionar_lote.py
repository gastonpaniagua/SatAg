"""Valida un lote GeoJSON y muestra sus medidas calculadas por Earth Engine.

Uso (desde la carpeta processing, con el venv activado y EE_PROJECT cargada):
    python -m satag.inspeccionar_lote ../data/lote-arroyo-cabral-01.geojson
"""

import sys
from pathlib import Path

from satag.conexion import FaltaConfiguracionError, inicializar_ee
from satag.lotes import LoteInvalidoError, a_geometria_ee, leer_anillo, medir_lote

# Distancia para descartar el borde del lote: los píxeles de 10 m que tocan el límite
# mezclan cultivo con camino o alambrado (píxeles "mixtos").
BUFFER_INTERIOR_M = 10
# Un píxel de Sentinel-2 en las bandas de 10 m cubre 100 m²: 1 ha = 100 píxeles.
PIXELES_POR_HA = 100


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

    # 2) Medidas en el servidor (un solo viaje a Earth Engine).
    try:
        inicializar_ee()
    except FaltaConfiguracionError as error:
        sys.exit(str(error))
    medidas = medir_lote(a_geometria_ee(anillo), BUFFER_INTERIOR_M)

    print(f"Lote: {propiedades.get('nombre', '(sin nombre)')}")
    print(f"  Superficie:  {medidas.superficie_ha:.2f} ha")
    print(f"  Perímetro:   {medidas.perimetro_m:.0f} m")
    print(f"  Centroide:   lat {medidas.centroide_lat:.5f}, lon {medidas.centroide_lon:.5f}")
    print(
        f"  Interior (sin {BUFFER_INTERIOR_M} m de borde): {medidas.superficie_interior_ha:.2f} ha"
        f" ≈ {medidas.superficie_interior_ha * PIXELES_POR_HA:.0f} píxeles Sentinel-2 de 10 m"
    )


if __name__ == "__main__":
    main()
