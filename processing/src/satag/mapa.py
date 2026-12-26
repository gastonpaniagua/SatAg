"""Mapa NDVI del lote (HU-06): PNG con leyenda para personas y PNG + límites para Leaflet (D8).

Escala de colores FIJA de 0 a 1 con la paleta secuencial "Greens" (un solo tono, de claro a oscuro):
el NDVI es una magnitud, y una escala fija hace comparables las fechas (no se reajusta en cada imagen).
Se evitan paletas arcoíris o rojo-verde, que las personas daltónicas no distinguen.
"""

import io
import json
import math
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from pathlib import Path

import ee
import matplotlib
import numpy as np
from matplotlib.cm import ScalarMappable
from matplotlib.colors import Normalize, to_rgba
from matplotlib.figure import Figure
from matplotlib.image import imsave
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.patheffects import withStroke

from satag.ndvi import Ventana

NDVI_MIN, NDVI_MAX = 0.0, 1.0  # valores fuera del rango se pintan con el color del extremo
PALETA = "Greens"
# Mapa de diferencias (HU-14): escala fija y simétrica, con el gris muy claro en "sin cambio".
# Marrón = bajó, verde azulado = subió: un par que se distingue con daltonismo.
DIFERENCIA_MAX = 0.8
PALETA_DIFERENCIA = "BrBG"
# Dentro del lote pero tapado: transparente parecería parte del campo, y en blanco, "sin cambio".
COLOR_SIN_DATO = "#8c8c8c"
TEXTO_SIN_DATO = "Sin dato (nubes o sombras)"
ATRIBUCION = "Contiene datos modificados de Copernicus Sentinel 2026"
# Contorno de las zonas anómalas: (color, trazo, texto). Naranja y azul se distinguen con daltonismo,
# y además cambia el trazo: el tipo no depende solo del color.
ESTILO_ZONA = {"baja": ("#d94801", "-", "NDVI bajo"), "alta": ("#08306b", "--", "NDVI alto")}
METROS_POR_GRADO_LAT = 110_574  # aproximación válida para distancias de pocos metros
METROS_POR_GRADO_LON_ECUADOR = 111_320


@dataclass(frozen=True)
class LimitesGeo:
    """Caja en latitud/longitud (EPSG:4326) para imageOverlay de Leaflet.

    La grilla de la imagen está en UTM, que no coincide exactamente con latitud/longitud:
    desvio_max_m dice cuánto se aparta como máximo una esquina real de la caja.
    """

    sur: float
    oeste: float
    norte: float
    este: float
    desvio_max_m: float


@dataclass(frozen=True)
class Contorno:
    """Contorno de una zona anómala en vértices (fila, columna) de píxel: el exterior y sus huecos."""

    tipo: str  # clave de ESTILO_ZONA
    anillos: list[list[tuple[int, int]]]


def colorear(valores: np.ndarray, dentro: np.ndarray) -> np.ndarray:
    """Convierte el NDVI en una imagen RGBA (uint8): gris si falta el dato, transparente fuera del lote."""
    paleta = matplotlib.colormaps[PALETA]
    # Fuera de 0-1 no hace falta recortar: la paleta ya pinta los extremos con su primer y último color.
    normalizado = (valores - NDVI_MIN) / (NDVI_MAX - NDVI_MIN)
    rgba = paleta(np.nan_to_num(normalizado, nan=0.0), bytes=True)
    return _marcar_sin_dato(rgba, valores, dentro)


def _marcar_sin_dato(rgba: np.ndarray, valores: np.ndarray, dentro: np.ndarray) -> np.ndarray:
    """Pinta de gris los píxeles del lote sin dato y deja transparente lo de afuera."""
    rgba[np.isnan(valores)] = np.round(np.array(to_rgba(COLOR_SIN_DATO)) * 255)
    rgba[~dentro.astype(bool)] = 0
    return rgba


def generar_overlay(valores: np.ndarray, dentro: np.ndarray) -> bytes:
    """PNG de 1 píxel por píxel Sentinel-2, sin leyenda: es lo que Leaflet estira sobre el mapa."""
    png = io.BytesIO()
    imsave(png, colorear(valores, dentro), format="png")
    return png.getvalue()


def guardar_overlay(valores: np.ndarray, dentro: np.ndarray, ruta: Path) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_bytes(generar_overlay(valores, dentro))


def dibujar_contornos(ejes, contornos: Sequence[Contorno]) -> None:
    """Dibuja cada zona con su número (1, 2, ...), en el mismo orden que la consola y el GeoJSON."""
    for numero, contorno in enumerate(contornos, start=1):
        color, trazo, _ = ESTILO_ZONA[contorno.tipo]
        for anillo in contorno.anillos:
            # imshow centra el píxel (0, 0) en el punto (0, 0): su esquina está medio píxel antes.
            ejes.plot([c - 0.5 for _, c in anillo], [f - 0.5 for f, _ in anillo], color=color, linestyle=trazo, linewidth=1.3)
        exterior = contorno.anillos[0]
        ejes.annotate(
            str(numero),
            xy=(max(c for _, c in exterior) - 0.5, min(f for f, _ in exterior) - 0.5),
            xytext=(3, 0), textcoords="offset points", va="top", fontsize=9, fontweight="bold", color=color,
            path_effects=[withStroke(linewidth=2.5, foreground="white")],
        )
    tipos = [t for t in ESTILO_ZONA if any(c.tipo == t for c in contornos)]
    if tipos:
        muestras = [Line2D([], [], color=ESTILO_ZONA[t][0], linestyle=ESTILO_ZONA[t][1], label=ESTILO_ZONA[t][2]) for t in tipos]
        ejes.legend(
            handles=muestras, title="Respecto de la mediana del lote", title_fontsize=8, fontsize=8,
            loc="upper center", bbox_to_anchor=(0.5, 0), ncols=len(tipos), frameon=False,
        )


def guardar_mapa_con_leyenda(
    valores: np.ndarray, dentro: np.ndarray, ruta: Path, titulo: str, subtitulo: str, contornos: Sequence[Contorno] = ()
) -> None:
    """PNG para leer: el mapa con su barra de colores (leyenda), título, atribución y zonas anómalas.

    Usa Figure directamente (sin pyplot): no abre ventanas y funciona en la CI, sin pantalla.
    """
    figura = Figure(figsize=(7, 6), dpi=120, facecolor="white")
    ejes = figura.add_subplot()
    ejes.imshow(colorear(valores, dentro), interpolation="nearest")
    ejes.set_axis_off()
    ejes.set_title(f"{titulo}\n{subtitulo}", fontsize=10, color="#222222")
    dibujar_contornos(ejes, contornos)
    barra = figura.colorbar(ScalarMappable(Normalize(NDVI_MIN, NDVI_MAX), PALETA), ax=ejes, fraction=0.04, pad=0.03)
    barra.set_label("NDVI", color="#444444")
    barra.ax.tick_params(colors="#444444", labelsize=8)
    if np.isnan(valores[dentro.astype(bool)]).any():
        # En la figura y no en los ejes: ahí reemplazaría a la leyenda de las zonas.
        figura.legend(handles=[Patch(color=COLOR_SIN_DATO, label=TEXTO_SIN_DATO)], loc="lower right", frameon=False, fontsize=8)
    figura.text(0.01, 0.01, f"{ATRIBUCION} · píxel de 10 m", fontsize=7, color="#666666")

    ruta.parent.mkdir(parents=True, exist_ok=True)
    figura.savefig(ruta, bbox_inches="tight")


def colorear_diferencia(valores: np.ndarray, dentro: np.ndarray) -> np.ndarray:
    """Convierte la diferencia en una imagen RGBA (uint8): gris si falta el dato, transparente fuera del lote."""
    normalizado = (valores + DIFERENCIA_MAX) / (2 * DIFERENCIA_MAX)  # -0,8 → 0; sin cambio → 0,5; 0,8 → 1
    rgba = matplotlib.colormaps[PALETA_DIFERENCIA](np.nan_to_num(normalizado, nan=0.5), bytes=True)
    return _marcar_sin_dato(rgba, valores, dentro)


def guardar_mapa_diferencia(
    valores: np.ndarray, dentro: np.ndarray, ruta: Path, titulo: str, subtitulo: str
) -> None:
    """PNG para leer: cuánto cambió el NDVI de cada píxel entre dos fechas."""
    figura = Figure(figsize=(7, 6), dpi=120, facecolor="white")
    ejes = figura.add_subplot()
    ejes.imshow(colorear_diferencia(valores, dentro), interpolation="nearest")
    ejes.set_axis_off()
    ejes.set_title(f"{titulo}\n{subtitulo}", fontsize=10, color="#222222")
    escala = ScalarMappable(Normalize(-DIFERENCIA_MAX, DIFERENCIA_MAX), PALETA_DIFERENCIA)
    barra = figura.colorbar(escala, ax=ejes, fraction=0.04, pad=0.03)
    barra.set_label("Cambio de NDVI (negativo: bajó · positivo: subió)", color="#444444", fontsize=8)
    barra.ax.tick_params(colors="#444444", labelsize=8)
    if np.isnan(valores[dentro.astype(bool)]).any():
        ejes.legend(handles=[Patch(color=COLOR_SIN_DATO, label="Sin dato en alguna de las fechas (nubes o sombras)")],
                    loc="upper center", bbox_to_anchor=(0.5, 0), frameon=False, fontsize=8)
    figura.text(0.01, 0.01, f"{ATRIBUCION} · píxel de 10 m", fontsize=7, color="#666666")

    ruta.parent.mkdir(parents=True, exist_ok=True)
    figura.savefig(ruta, bbox_inches="tight")


def envolvente_y_desvio(esquinas: list[tuple[float, float]]) -> LimitesGeo:
    """Caja lat/lon que envuelve las 4 esquinas (lon, lat) y el desvío máximo en metros.

    El desvío es, para cada esquina real, la distancia a la esquina más cercana de la caja.
    No depende del orden en que vengan las esquinas.
    """
    lons = [lon for lon, _ in esquinas]
    lats = [lat for _, lat in esquinas]
    oeste, este, sur, norte = min(lons), max(lons), min(lats), max(lats)
    m_por_grado_lon = METROS_POR_GRADO_LON_ECUADOR * math.cos(math.radians((sur + norte) / 2))
    esquinas_caja = [(oeste, norte), (este, norte), (este, sur), (oeste, sur)]

    def distancia_m(a: tuple[float, float], b: tuple[float, float]) -> float:
        return math.hypot((a[0] - b[0]) * m_por_grado_lon, (a[1] - b[1]) * METROS_POR_GRADO_LAT)

    desvio = max(min(distancia_m(e, c) for c in esquinas_caja) for e in esquinas)
    return LimitesGeo(sur=sur, oeste=oeste, norte=norte, este=este, desvio_max_m=desvio)


def limites_geograficos(ventana: Ventana) -> LimitesGeo:
    """Transforma las esquinas de la ventana (UTM) a latitud/longitud con Earth Engine."""
    escala_x, _, x0, _, escala_y, y0 = ventana.transform
    x1, y1 = x0 + ventana.ancho * escala_x, y0 + ventana.alto * escala_y
    esquinas_utm = [[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]]
    rectangulo = ee.Geometry.Polygon([esquinas_utm], proj=ee.Projection(ventana.crs), geodesic=False)
    coords = rectangulo.transform("EPSG:4326", 0.001).coordinates().getInfo()[0][:4]
    return envolvente_y_desvio([(lon, lat) for lon, lat in coords])


def guardar_limites(limites: LimitesGeo, ruta: Path) -> None:
    """JSON con los límites en el formato de Leaflet: [[sur, oeste], [norte, este]]."""
    contenido = {
        "leaflet_bounds": [[limites.sur, limites.oeste], [limites.norte, limites.este]],
        "crs": "EPSG:4326",
        **asdict(limites),
    }
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(contenido, indent=2), encoding="utf-8")
