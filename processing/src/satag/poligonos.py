"""Convierte las zonas anómalas en polígonos con su superficie y su NDVI medio (HU-11).

El contorno y el NDVI medio se calculan localmente; Earth Engine solo pasa las coordenadas a
latitud/longitud y mide la superficie geodésica (D5).
"""

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

import ee
import numpy as np

from satag.anomalias import Zona
from satag.lotes import M2_POR_HA, Coordenada
from satag.ndvi import NdviLote, Ventana

Vertice = tuple[int, int]  # (fila, columna) de una esquina de píxel


@dataclass(frozen=True)
class ZonaMedida:
    """Zona anómala lista para guardar o mostrar."""

    tipo: str  # "baja" o "alta"
    anillos: list[list[Coordenada]]  # como en GeoJSON: (lon, lat), primero el contorno y después los huecos
    superficie_ha: float
    ndvi_medio: float


def anillos_de_zona(pixeles: np.ndarray) -> list[list[Vertice]]:
    """Contorno de la zona, siguiendo los bordes de los píxeles: primero el exterior y después los huecos.

    1. Cada lado de píxel que separa la zona de lo que no es zona es un tramo del contorno. Se orientan
       dejando la zona a la izquierda: el exterior queda antihorario y los huecos horarios (norma GeoJSON).
    2. Se encadenan los tramos hasta volver al punto de partida.
    3. Se sacan los vértices intermedios de los tramos rectos.
    Los anillos son cerrados: el último vértice repite el primero.
    """
    filas, columnas = pixeles.shape

    def es_zona(f: int, c: int) -> bool:
        return 0 <= f < filas and 0 <= c < columnas and bool(pixeles[f, c])

    salidas: dict[Vertice, list[Vertice]] = {}  # desde cada vértice, a qué vértices se puede ir
    for f, c in np.argwhere(pixeles).tolist():
        lados = (
            ((f + 1, c), (f + 1, c), (f + 1, c + 1)),  # sur: de oeste a este
            ((f, c + 1), (f + 1, c + 1), (f, c + 1)),  # este: de sur a norte
            ((f - 1, c), (f, c + 1), (f, c)),  # norte: de este a oeste
            ((f, c - 1), (f, c), (f + 1, c)),  # oeste: de norte a sur
        )
        for vecino, desde, hasta in lados:
            if not es_zona(*vecino):
                salidas.setdefault(desde, []).append(hasta)

    anillos = []
    while salidas:
        inicio = next(iter(salidas))
        anillo = [inicio]
        actual = _sacar_salida(salidas, inicio, direccion=None)
        while actual != inicio:
            direccion = (actual[0] - anillo[-1][0], actual[1] - anillo[-1][1])
            anillo.append(actual)
            actual = _sacar_salida(salidas, actual, direccion)
        anillos.append(_sin_vertices_intermedios(anillo))
    # El exterior es el único antihorario: su área con signo es positiva.
    return sorted(anillos, key=area_con_signo, reverse=True)


def _sacar_salida(salidas: dict[Vertice, list[Vertice]], vertice: Vertice, direccion: Vertice | None) -> Vertice:
    """Saca y devuelve el próximo vértice.

    Si dos píxeles de la zona se tocan solo por la esquina, de ese vértice salen dos tramos: se dobla a la
    derecha. Así un hueco que toca el borde queda como anillo aparte, y ningún anillo se toca a sí mismo
    (eso haría inválido al polígono).
    """
    opciones = salidas[vertice]
    elegida = opciones[0]
    if len(opciones) > 1 and direccion is not None:
        d_fila, d_columna = direccion
        elegida = (vertice[0] + d_columna, vertice[1] - d_fila)  # giro a la derecha (las filas crecen al sur)
    opciones.remove(elegida)
    if not opciones:
        del salidas[vertice]
    return elegida


def _sin_vertices_intermedios(anillo: list[Vertice]) -> list[Vertice]:
    """Deja solo las esquinas y cierra el anillo."""
    esquinas = [
        v
        for i, v in enumerate(anillo)
        # Anterior y siguiente comparten fila o columna: el vértice está en medio de un tramo recto.
        if anillo[i - 1][0] != anillo[(i + 1) % len(anillo)][0] and anillo[i - 1][1] != anillo[(i + 1) % len(anillo)][1]
    ]
    return [*esquinas, esquinas[0]]


def area_con_signo(anillo: Sequence[Vertice]) -> float:
    """Área en píxeles (fórmula del cordón): positiva si el anillo es antihorario visto en el mapa."""
    return sum(f1 * c2 - f2 * c1 for (f1, c1), (f2, c2) in zip(anillo, anillo[1:])) / 2


def a_coordenadas_utm(anillo: Sequence[Vertice], ventana: Ventana) -> list[list[float]]:
    """Pasa vértices (fila, columna) a coordenadas (x, y) en metros de la grilla de la imagen."""
    escala_x, _, x0, _, escala_y, y0 = ventana.transform
    return [[x0 + columna * escala_x, y0 + fila * escala_y] for fila, columna in anillo]


def medir_zonas(zonas_por_tipo: Mapping[str, Sequence[Zona]], ndvi: NdviLote) -> list[ZonaMedida]:
    """Polígono en lat/lon, superficie geodésica y NDVI medio de cada zona, con un único getInfo() (D16)."""
    zonas = [(tipo, zona) for tipo, lista in zonas_por_tipo.items() for zona in lista]
    if not zonas:
        return []
    proyeccion = ee.Projection(ndvi.ventana.crs)
    pedidos = []
    for _, zona in zonas:
        anillos = [a_coordenadas_utm(a, ndvi.ventana) for a in anillos_de_zona(zona.pixeles)]
        poligono = ee.Geometry.Polygon(anillos, proj=proyeccion, geodesic=False)
        pedidos.append(ee.Dictionary({
            "anillos": poligono.transform("EPSG:4326", 0.001).coordinates(),
            "area_m2": poligono.area(maxError=0.01),
        }))
    respuestas = ee.List(pedidos).getInfo()
    return [
        ZonaMedida(
            tipo=tipo,
            anillos=[[(lon, lat) for lon, lat in anillo] for anillo in r["anillos"]],
            superficie_ha=r["area_m2"] / M2_POR_HA,
            ndvi_medio=ndvi_medio(zona, ndvi.valores),
        )
        for (tipo, zona), r in zip(zonas, respuestas, strict=True)
    ]


def ndvi_medio(zona: Zona, valores: np.ndarray) -> float:
    return float(valores[zona.pixeles].astype(np.float64).mean())


def zonas_a_geojson(zonas: Sequence[ZonaMedida], datos_analisis: Mapping[str, object]) -> dict:
    """FeatureCollection con una zona por elemento, lista para Leaflet.

    'datos_analisis' (imagen, mediana, aviso, ...) va en el nivel superior: GeoJSON admite campos propios ahí.
    Las coordenadas llevan 7 decimales (alrededor de 1 cm).
    """
    return {
        "type": "FeatureCollection",
        **datos_analisis,
        "features": [
            {
                "type": "Feature",
                "properties": {
                    "numero": numero,
                    "tipo": z.tipo,
                    "superficie_ha": round(z.superficie_ha, 2),
                    "ndvi_medio": round(z.ndvi_medio, 3),
                },
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [[[round(lon, 7), round(lat, 7)] for lon, lat in anillo] for anillo in z.anillos],
                },
            }
            for numero, z in enumerate(zonas, start=1)
        ],
    }


def guardar_zonas(zonas: Sequence[ZonaMedida], datos_analisis: Mapping[str, object], ruta: Path) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    contenido = zonas_a_geojson(zonas, datos_analisis)
    ruta.write_text(json.dumps(contenido, ensure_ascii=False, indent=2), encoding="utf-8")
