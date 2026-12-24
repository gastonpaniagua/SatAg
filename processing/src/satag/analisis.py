"""Análisis completo de una imagen de un lote: NDVI, estadísticas, zonas anómalas y límites del mapa.

Es el núcleo que comparten el comando analizar_ndvi y el worker. No guarda nada.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

from satag.anomalias import AnomaliasNdvi, Zona, agrupar_en_zonas, detectar_anomalias
from satag.estadisticas import MINIMO_VALIDO_PCT, EstadisticasNdvi, calcular_estadisticas
from satag.lotes import Coordenada, a_geometria_ee
from satag.mapa import LimitesGeo, limites_geograficos
from satag.ndvi import NdviLote, ndvi_del_lote
from satag.poligonos import ZonaMedida, medir_zonas


class SuperficieInsuficienteError(RuntimeError):
    """La imagen tiene menos superficie válida del lote que el mínimo (por ejemplo, por nubes)."""


@dataclass(frozen=True)
class AnalisisImagen:
    ndvi: NdviLote
    estadisticas: EstadisticasNdvi
    anomalias: AnomaliasNdvi
    zonas: dict[str, list[Zona]]  # por tipo ("baja" y "alta"), en píxeles
    medidas: Sequence[ZonaMedida]  # las mismas zonas, como polígonos en lat/lon
    limites: LimitesGeo


def verificar_superficie_valida(
    estadisticas: EstadisticasNdvi, fecha: date, minimo_pct: float = MINIMO_VALIDO_PCT
) -> None:
    """Corta el análisis si la parte válida del lote es menor al mínimo, e informa el porcentaje."""
    # Un lote totalmente tapado da 0 %, que siempre queda por debajo del mínimo: no necesita caso aparte.
    if estadisticas.porcentaje_valido < minimo_pct:
        raise SuperficieInsuficienteError(
            f"La imagen del {fecha} tiene {estadisticas.porcentaje_valido:.1f} % del lote sin nubes ni sombras "
            f"(mínimo: {minimo_pct:.0f} %). No se analiza. Probá satag.buscar_imagenes para ver otras fechas."
        )


def analizar_imagen(anillo: list[Coordenada], fecha: date) -> AnalisisImagen:
    """Analiza la imagen de una fecha. Earth Engine ya debe estar inicializado."""
    ndvi = ndvi_del_lote(a_geometria_ee(anillo), fecha)
    estadisticas = calcular_estadisticas(ndvi.valores, ndvi.dentro)
    verificar_superficie_valida(estadisticas, fecha)
    anomalias = detectar_anomalias(ndvi.valores, ndvi.dentro)
    zonas = {"baja": agrupar_en_zonas(anomalias.baja), "alta": agrupar_en_zonas(anomalias.alta)}
    return AnalisisImagen(
        ndvi=ndvi,
        estadisticas=estadisticas,
        anomalias=anomalias,
        zonas=zonas,
        medidas=medir_zonas(zonas, ndvi),
        limites=limites_geograficos(ndvi.ventana),
    )
