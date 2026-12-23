"""Gráfico de la serie temporal del NDVI (HU-13): PNG para leer."""

from collections.abc import Sequence
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

from matplotlib.dates import AutoDateLocator, DateFormatter
from matplotlib.figure import Figure

from satag.mapa import ATRIBUCION, NDVI_MAX, NDVI_MIN
from satag.serie import PuntoSerie

COLOR_SERIE = "#238b45"
COLOR_DESCARTADA = "#8c8c8c"


def dibujar_serie(
    ejes, utiles: Sequence[PuntoSerie], descartadas: Sequence[PuntoSerie], desde: date, hasta: date
) -> None:
    """Línea con un punto por imagen útil y una marca gris, abajo, por cada imagen descartada.

    La escala de NDVI es fija (0 a 1), como en el mapa: así se pueden comparar lotes y períodos.
    El eje horizontal es el tiempo real: los huecos sin imágenes útiles se ven como huecos.
    """
    fechas = [p.adquirida_utc for p in utiles]
    valores = [p.ndvi_medio for p in utiles]
    ejes.plot(fechas, valores, color=COLOR_SERIE, linewidth=2, marker="o", markersize=8, markeredgecolor="white",
              label="NDVI medio del lote", clip_on=False, zorder=3)
    if descartadas:
        ejes.plot([p.adquirida_utc for p in descartadas], [0.02] * len(descartadas), color=COLOR_DESCARTADA,
                  linestyle="none", marker="|", markersize=9, label="Imagen descartada (nubes o sombras)")

    # Solo se rotulan el primero, el máximo, el mínimo y el último: un número por punto taparía la línea.
    for i in sorted({0, valores.index(max(valores)), valores.index(min(valores)), len(valores) - 1}):
        ejes.annotate(f"{valores[i]:.2f}", (fechas[i], valores[i]), xytext=(0, 9), textcoords="offset points",
                      ha="center", fontsize=9, color="#222222")

    inicio = datetime.combine(desde, time.min, tzinfo=timezone.utc)
    fin = datetime.combine(hasta + timedelta(days=1), time.min, tzinfo=timezone.utc)
    ejes.set_xlim(inicio, fin)
    ejes.set_ylim(NDVI_MIN, NDVI_MAX)
    ejes.xaxis.set_major_locator(AutoDateLocator(tz=timezone.utc, maxticks=9))
    ejes.xaxis.set_major_formatter(DateFormatter("%d/%m/%y", tz=timezone.utc))
    ejes.set_ylabel("NDVI medio", color="#444444")
    ejes.tick_params(colors="#444444", labelsize=8)
    ejes.grid(axis="y", color="#e5e5e5", linewidth=0.8)
    ejes.set_axisbelow(True)
    ejes.spines[["top", "right", "left"]].set_visible(False)
    ejes.legend(loc="upper center", bbox_to_anchor=(0.5, -0.1), ncols=2, frameon=False, fontsize=8)


def guardar_grafico(
    utiles: Sequence[PuntoSerie], descartadas: Sequence[PuntoSerie], desde: date, hasta: date, titulo: str, ruta: Path
) -> None:
    figura = Figure(figsize=(9, 4.5), dpi=120, facecolor="white")  # sin pyplot: funciona sin pantalla
    ejes = figura.add_subplot()
    dibujar_serie(ejes, utiles, descartadas, desde, hasta)
    ejes.set_title(titulo, fontsize=10, color="#222222", pad=14)
    figura.text(0.01, -0.06, ATRIBUCION, fontsize=7, color="#666666")
    ruta.parent.mkdir(parents=True, exist_ok=True)
    figura.savefig(ruta, bbox_inches="tight")
