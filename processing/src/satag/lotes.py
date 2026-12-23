"""Carga y validación de lotes guardados como GeoJSON.

La validación local (estructura, coordenadas, anillo) no necesita Earth Engine,
así un archivo mal formado se detecta antes de mandar nada al servidor.
"""

import json
from dataclasses import dataclass
from pathlib import Path

import ee

M2_POR_HA = 10_000

# Rectángulo aproximado que contiene a la provincia de Córdoba, en grados (EPSG:4326).
# Sirve para detectar coordenadas invertidas ([lat, lon] en vez de [lon, lat]) o un lote fuera de zona.
LON_MIN, LON_MAX = -66.0, -61.5
LAT_MIN, LAT_MAX = -35.1, -29.4

Coordenada = tuple[float, float]


class LoteInvalidoError(ValueError):
    """El GeoJSON no describe un lote utilizable."""


def leer_anillo(ruta: Path) -> tuple[dict, list[Coordenada]]:
    """Lee el GeoJSON y devuelve (properties, anillo exterior) después de validarlo."""
    datos = json.loads(ruta.read_text(encoding="utf-8"))

    features = datos.get("features", [])
    if datos.get("type") != "FeatureCollection" or len(features) != 1:
        raise LoteInvalidoError("Se espera un FeatureCollection con exactamente un Feature.")

    return features[0].get("properties", {}), anillo_de_geometria(features[0].get("geometry") or {})


def anillo_de_geometria(geometria: dict) -> list[Coordenada]:
    """Valida una geometría GeoJSON y devuelve su anillo exterior."""
    if geometria.get("type") != "Polygon":
        raise LoteInvalidoError(f"Se espera un Polygon, llegó: {geometria.get('type')}.")
    if len(geometria["coordinates"]) != 1:
        raise LoteInvalidoError("El polígono tiene huecos interiores; por ahora no se soportan.")

    anillo = [(float(lon), float(lat)) for lon, lat in geometria["coordinates"][0]]
    _validar_anillo(anillo)
    return anillo


def _validar_anillo(anillo: list[Coordenada]) -> None:
    # Un polígono necesita al menos 3 vértices distintos + el de cierre.
    if len(anillo) < 4:
        raise LoteInvalidoError("El polígono tiene menos de 3 vértices.")
    # GeoJSON exige que el anillo termine en el mismo punto donde empieza.
    if anillo[0] != anillo[-1]:
        raise LoteInvalidoError("El anillo no está cerrado (el primer y el último punto difieren).")

    for lon, lat in anillo:
        if not (LON_MIN <= lon <= LON_MAX and LAT_MIN <= lat <= LAT_MAX):
            raise LoteInvalidoError(
                f"El punto ({lon}, {lat}) está fuera de Córdoba. "
                "¿Están invertidas las coordenadas? GeoJSON usa [longitud, latitud]."
            )

    cruce = _buscar_autointerseccion(anillo)
    if cruce:
        raise LoteInvalidoError(f"El borde se cruza a sí mismo entre los lados {cruce[0]} y {cruce[1]}.")


def _buscar_autointerseccion(anillo: list[Coordenada]) -> tuple[int, int] | None:
    """Compara cada lado con los demás (no contiguos) para ver si se cruzan.

    Con unas decenas de vértices, el O(n²) es instantáneo y evita sumar una dependencia.
    Los lados que comparten un vértice (incluidos el primero y el último) nunca cuentan
    como cruce, porque _se_cruzan exige que cada segmento deje al otro estrictamente a ambos lados.
    """
    lados = list(zip(anillo, anillo[1:]))
    n = len(lados)
    for i in range(n):
        for j in range(i + 2, n):
            if _se_cruzan(*lados[i], *lados[j]):
                return i, j
    return None


def _se_cruzan(a: Coordenada, b: Coordenada, c: Coordenada, d: Coordenada) -> bool:
    """True si el segmento AB cruza al CD (test de orientación con producto cruz)."""

    def orientacion(p: Coordenada, q: Coordenada, r: Coordenada) -> float:
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])

    d1, d2 = orientacion(c, d, a), orientacion(c, d, b)
    d3, d4 = orientacion(a, b, c), orientacion(a, b, d)
    return (d1 * d2 < 0) and (d3 * d4 < 0)


def a_geometria_ee(anillo: list[Coordenada]) -> ee.Geometry:
    """Convierte el anillo validado en una geometría de Earth Engine.

    geodesic=True: los lados siguen la curvatura de la Tierra, que es lo correcto para
    coordenadas en grados (a escala de un lote la diferencia es mínima).
    """
    return ee.Geometry.Polygon([anillo], proj="EPSG:4326", geodesic=True)


@dataclass(frozen=True)
class MedidasLote:
    """Medidas de un lote calculadas por Earth Engine (geodésicas)."""

    superficie_ha: float
    perimetro_m: float
    centroide_lat: float
    centroide_lon: float
    superficie_interior_ha: float


def medir_lote(lote: ee.Geometry, buffer_interior_m: float) -> MedidasLote:
    """Calcula superficie, perímetro, centroide y superficie interior (sin el borde).

    Arma un solo ee.Dictionary y lo pide con un único getInfo(): un viaje al servidor (D16).
    El buffer negativo descarta la franja del borde, donde los píxeles mezclan cultivo
    con camino o alambrado.
    """
    datos = ee.Dictionary({
        "area_m2": lote.area(maxError=1),
        "perimetro_m": lote.perimeter(maxError=1),
        "centroide": lote.centroid(maxError=1).coordinates(),
        "area_interior_m2": lote.buffer(-buffer_interior_m, maxError=1).area(maxError=1),
    }).getInfo()
    lon, lat = datos["centroide"]
    return MedidasLote(
        superficie_ha=datos["area_m2"] / M2_POR_HA,
        perimetro_m=datos["perimetro_m"],
        centroide_lat=lat,
        centroide_lon=lon,
        superficie_interior_ha=datos["area_interior_m2"] / M2_POR_HA,
    )
