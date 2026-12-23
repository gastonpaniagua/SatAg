"""Diferencia de NDVI de un lote entre dos fechas, píxel a píxel (HU-14). Funciones puras: no usan Earth Engine."""

from dataclasses import dataclass

import numpy as np

from satag.ndvi import NdviLote


class FechasNoComparablesError(ValueError):
    """Los dos análisis no se pueden restar: están en orden inverso o en grillas distintas."""


@dataclass(frozen=True)
class DiferenciaNdvi:
    """NDVI de la fecha final menos el de la inicial. Positivo: subió; negativo: bajó.

    'valores' es NaN fuera del lote y donde a alguna de las dos fechas le falta el dato (nube o sombra).
    """

    valores: np.ndarray
    dentro: np.ndarray
    inicial: NdviLote
    final: NdviLote


def calcular_diferencia(inicial: NdviLote, final: NdviLote) -> DiferenciaNdvi:
    """Resta dos fechas del mismo lote.

    Las dos matrices tienen que estar en la misma grilla: si no, se restarían píxeles de lugares distintos.
    """
    if inicial.adquirida_utc >= final.adquirida_utc:
        raise FechasNoComparablesError(
            f"La fecha inicial ({inicial.adquirida_utc:%Y-%m-%d}) tiene que ser anterior "
            f"a la final ({final.adquirida_utc:%Y-%m-%d})."
        )
    if inicial.ventana != final.ventana:
        raise FechasNoComparablesError(
            f"Las imágenes {inicial.id_imagen} y {final.id_imagen} están en grillas distintas: "
            "no se pueden restar píxel a píxel."
        )
    # NaN menos cualquier valor da NaN: solo quedan los píxeles con dato en las dos fechas.
    return DiferenciaNdvi(
        valores=final.valores - inicial.valores,
        dentro=inicial.dentro,  # mismo lote y misma grilla: el interior es el mismo en las dos fechas
        inicial=inicial,
        final=final,
    )
