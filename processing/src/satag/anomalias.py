"""Detección de zonas con NDVI anómalo dentro de un lote (HU-10 y HU-12). Funciones puras: no usan Earth Engine.

"Anómalo" quiere decir distinto del resto del lote en esa imagen. No indica la causa.
"""

from dataclasses import dataclass

import numpy as np

# Diferencia de NDVI con la mediana del lote a partir de la cual un píxel es anómalo (D22).
UMBRAL_ANOMALIA = 0.10

# Tamaño mínimo de una zona: 20 píxeles de 10 x 10 m = 0,20 ha (D23).
MINIMO_ZONA_PIXELES = 20


@dataclass(frozen=True)
class AnomaliasNdvi:
    """Píxeles anómalos de un lote: dos matrices booleanas con la misma forma que el NDVI."""

    baja: np.ndarray  # NDVI por debajo de la mediana en más del umbral
    alta: np.ndarray  # NDVI por encima de la mediana en más del umbral
    mediana: float | None  # None si el lote no tiene píxeles válidos
    umbral: float


def detectar_anomalias(valores: np.ndarray, dentro: np.ndarray, umbral: float = UMBRAL_ANOMALIA) -> AnomaliasNdvi:
    """Marca los píxeles que se apartan de la mediana del lote en más del umbral.

    Los píxeles de fuera del lote o sin dato (NaN: nube o sombra) no cuentan para la mediana ni se marcan.
    """
    if umbral <= 0:
        raise ValueError(f"El umbral debe ser mayor que 0 (recibido: {umbral}).")
    validos = dentro.astype(bool) & ~np.isnan(valores)
    if not validos.any():
        vacia = np.zeros(valores.shape, dtype=bool)
        return AnomaliasNdvi(baja=vacia, alta=vacia.copy(), mediana=None, umbral=umbral)

    ndvi = valores.astype(np.float64)
    mediana = float(np.median(ndvi[validos]))
    diferencia = ndvi - mediana  # NaN donde no hay dato: toda comparación con NaN da False
    return AnomaliasNdvi(
        baja=validos & (diferencia < -umbral),
        alta=validos & (diferencia > umbral),
        mediana=mediana,
        umbral=umbral,
    )


@dataclass(frozen=True)
class Zona:
    """Grupo de píxeles anómalos del mismo tipo que se tocan por un lado."""

    pixeles: np.ndarray  # matriz booleana con la forma del NDVI: True en los píxeles de la zona

    @property
    def cantidad_pixeles(self) -> int:
        return int(self.pixeles.sum())


def agrupar_en_zonas(mascara: np.ndarray, minimo_pixeles: int = MINIMO_ZONA_PIXELES) -> list[Zona]:
    """Agrupa los píxeles marcados que se tocan y descarta los grupos menores al mínimo (HU-12).

    Se recorre la matriz; al encontrar un píxel marcado sin visitar, se lo sigue por sus vecinos hasta
    completar el grupo. Vecinos son los 4 que comparten un lado: dos píxeles unidos solo por una esquina
    son zonas distintas (así cada zona se puede dibujar como un único polígono válido).
    Devuelve las zonas de mayor a menor; con igual tamaño, en el orden de la matriz.
    """
    if minimo_pixeles < 1:
        raise ValueError(f"El mínimo de píxeles debe ser al menos 1 (recibido: {minimo_pixeles}).")
    filas, columnas = mascara.shape
    pendientes = mascara.astype(bool)  # astype copia: la matriz recibida no se modifica
    zonas = []
    for inicio in np.argwhere(pendientes):
        fila, columna = map(int, inicio)
        if not pendientes[fila, columna]:
            continue  # ya quedó en una zona anterior
        zona = np.zeros((filas, columnas), dtype=bool)
        pendientes[fila, columna] = False
        por_visitar = [(fila, columna)]
        while por_visitar:
            f, c = por_visitar.pop()
            zona[f, c] = True
            for vf, vc in ((f - 1, c), (f + 1, c), (f, c - 1), (f, c + 1)):
                if 0 <= vf < filas and 0 <= vc < columnas and pendientes[vf, vc]:
                    pendientes[vf, vc] = False
                    por_visitar.append((vf, vc))
        zonas.append(Zona(zona))
    grandes = [z for z in zonas if z.cantidad_pixeles >= minimo_pixeles]
    return sorted(grandes, key=lambda z: z.cantidad_pixeles, reverse=True)
