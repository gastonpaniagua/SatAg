import type { Zona } from './api'
import { decimal, hectareas } from './formato'

/** Paleta "Greens" de 0 a 1: la misma escala fija con que el procesamiento pinta el mapa (D19). */
export const ESCALA_NDVI = ['#f7fcf5', '#e5f5e0', '#c7e9c0', '#a0d99b', '#73c476', '#40aa5d', '#228a44', '#006c2c', '#00441b']

/** Gris con que el procesamiento pinta los píxeles del lote sin dato (COLOR_SIN_DATO). */
export const COLOR_SIN_DATO = '#8c8c8c'

/** Cambian el color y el trazo: el tipo de zona no depende solo del color. Igual que en los mapas de Python. */
export const ESTILO_ZONA = {
  baja: { color: '#d94801', trazo: undefined, texto: 'NDVI bajo' },
  alta: { color: '#08306b', trazo: '6 5', texto: 'NDVI alto' },
}

export function describirZona({ numero, tipo, superficieHa, ndviMedia }: Zona['properties']): string {
  return `Zona ${numero}: ${ESTILO_ZONA[tipo].texto}, ${hectareas(superficieHa)}, media ${decimal(ndviMedia)}`
}
