import { cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { simularApi } from './apiDePrueba'
import type { Analisis, Zona } from './api'
import { Lotes } from './Lotes'

const poligono = (oeste: number, sur: number, este: number, norte: number) => ({
  type: 'Polygon' as const,
  coordinates: [[[oeste, norte], [este, norte], [este, sur], [oeste, sur], [oeste, norte]] as [number, number][]],
})
const LOTE = { id: 10, nombre: 'Norte', superficieHa: 87.58, geometria: poligono(-63.41, -32.53, -63.4, -32.52) }

function hecho(id: number, fecha: string, ndviMedia: number): Analisis {
  const resultado = {
    imagenId: `IMG_${id}`, adquiridaEn: `${fecha}T14:21:35Z`, porcentajeValido: 87.5, ndviMedia, ndviDesvio: 0.08,
    ndviP10: 0.61, ndviP50: 0.72, ndviP90: 0.85, zonas: 2, limitesMapa: { sur: -32.53, oeste: -63.41, norte: -32.52, este: -63.4 },
  }
  return { id, fecha, estado: 'hecho', resultado }
}
const zona = (numero: number, tipo: 'baja' | 'alta', geometry: Zona['geometry']): Zona => ({
  type: 'Feature', properties: { numero, tipo, superficieHa: 1.28, ndviMedia: 0.5 }, geometry,
})
// La primera va de la mitad del lote hacia el este y el sur.
const ZONAS = [zona(1, 'baja', poligono(-63.405, -32.53, -63.4, -32.525)), zona(2, 'alta', poligono(-63.41, -32.521, -63.409, -32.52))]

const BASE: Parameters<typeof simularApi>[0] = {
  'GET /api/establecimientos/1/lotes': [[200, [LOTE]]],
  'GET /api/lotes/10/solicitudes': [
    [200, [{ id: 1, desde: '2025-12-01', hasta: '2026-01-31', estado: 'hecha', errorMensaje: null, imagenes: 5, imagenesTerminadas: 4 }]],
  ],
  'GET /api/lotes/10/analisis': [
    [200, [hecho(1, '2025-12-29', 0.704), hecho(2, '2026-01-10', 0.756), hecho(4, '2026-01-20', 0.801), { id: 3, fecha: '2026-01-25', estado: 'sin_datos', resultado: null }, { id: 5, fecha: '2026-01-30', estado: 'pendiente', resultado: null }]],
  ],
  'GET /api/analisis/1/zonas': [[200, { type: 'FeatureCollection', features: ZONAS }]],
  'GET /api/analisis/4/zonas': [[200, { type: 'FeatureCollection', features: [] }]],
}

beforeEach(() => {
  // jsdom no calcula tamaños, y Leaflet necesita uno para encuadrar.
  vi.spyOn(HTMLElement.prototype, 'clientWidth', 'get').mockReturnValue(800)
  vi.spyOn(HTMLElement.prototype, 'clientHeight', 'get').mockReturnValue(600)
  document.title = 'SatAg'
})
afterEach(cleanup)

/** Abre el informe de la primera fecha, que no es la que se elige sola. */
async function abrirInforme() {
  simularApi(BASE)
  render(<Lotes establecimiento={{ id: 1, nombre: 'La Juanita', localidad: 'Arroyo Cabral' }}>{null}</Lotes>)
  await userEvent.click(await screen.findByRole('button', { name: /Norte/ }))
  await userEvent.selectOptions(await screen.findByRole('combobox', { name: 'Fecha de la imagen' }), '29/12/2025')
  await screen.findByRole('list', { name: 'Zonas' })
  await userEvent.click(screen.getByRole('button', { name: 'Ver informe' }))
  return within(screen.getByRole('article', { name: 'Informe del lote' }))
}

test('informa el lote y la fecha elegida, con sus estadísticas y sus zonas', async () => {
  const informe = await abrirInforme()

  informe.getByRole('heading', { name: 'Informe: Norte' })
  informe.getByText('La Juanita (Arroyo Cabral) · 87,58 ha · Imagen Sentinel-2 del 29/12/2025')
  expect(informe.getByText('Media').nextElementSibling?.textContent).toBe('0,70')
  expect(informe.getAllByRole('listitem').map((z) => z.textContent)).toEqual([
    'Zona 1: NDVI bajo, 1,28 ha, media 0,50',
    'Zona 2: NDVI alto, 1,28 ha, media 0,50',
  ])
})

test('lista todas las imágenes válidas con su ID, y cuenta las que no tienen resultado', async () => {
  const informe = await abrirInforme()

  const filas = informe.getAllByRole('row').slice(1)
  expect(filas.map((fila) => within(fila).getAllByRole('cell').map((c) => c.textContent))).toEqual([
    ['29/12/2025', '0,70', '87,5 %', 'IMG_1'],
    ['10/01/2026', '0,76', '87,5 %', 'IMG_2'],
    ['20/01/2026', '0,80', '87,5 %', 'IMG_4'],
  ])
  informe.getByText('Imágenes descartadas por nubes: 1')
  informe.getByText('Imágenes todavía en análisis: 1')
  expect(informe.queryByText(/no se pudieron analizar/)).toBeNull()
  // El gráfico del informe no se puede tocar: la fecha ya está elegida.
  informe.getByRole('img', { name: /NDVI medio de 3 fechas/ })
  expect(document.querySelector('.informe .franja')).toBeNull()
})

test('incluye el aviso de que no diagnostica y la atribución con los años de las imágenes', async () => {
  const informe = await abrirInforme()

  informe.getByText('Sin dato (nubes o sombras)')
  informe.getByText(/no diagnostica su causa/)
  informe.getByText(/Contiene datos modificados de Copernicus Sentinel 2025, 2026\./)
})

test('los mapas ubican el NDVI, el contorno y las zonas en metros', async () => {
  const informe = await abrirInforme()

  const [ndvi, conZonas] = ['NDVI', 'Zonas distintas al resto del lote'].map((name) => informe.getByRole('img', { name }))
  const imagen = ndvi!.querySelector('image')!
  expect(imagen.getAttribute('href')).toBe('/api/analisis/1/mapa')
  // 0,01° son 1112 m de norte a sur, y 938 m de este a oeste a 32,5° de latitud.
  expect(Number(imagen.getAttribute('height'))).toBeCloseTo(1112, 0)
  expect(Number(imagen.getAttribute('width'))).toBeCloseTo(937.5, 0)
  expect(ndvi!.querySelector('.contorno')?.getAttribute('d')).toBe('M0.0 0.0L937.5 0.0L937.5 1111.9L0.0 1111.9L0.0 0.0Z')
  expect(ndvi!.querySelectorAll('.borde-zona')).toHaveLength(0)

  const zonas = [...conZonas!.querySelectorAll('.borde-zona')]
  expect(zonas.map((z) => [z.getAttribute('stroke'), z.getAttribute('stroke-dasharray')])).toEqual([['#d94801', null], ['#08306b', '6 5']])
  expect(zonas[0]!.getAttribute('d')).toMatch(/^M468\.8 556\.0L937\.5 556\.0L937\.5 1111\.9/)
  expect([...conZonas!.querySelectorAll('.numero-zona')].map((n) => n.textContent)).toEqual(['1', '2'])
})

test('si el mapa no carga, el informe lo avisa', async () => {
  const informe = await abrirInforme()
  expect(informe.queryByRole('alert')).toBeNull()

  fireEvent.error(document.querySelector('.informe image')!)

  expect(informe.getByRole('alert').textContent).toMatch(/No se pudo cargar el mapa de NDVI/)
})

test('imprime con un nombre de archivo útil, y al volver sigue la misma fecha', async () => {
  const imprimir = vi.fn()
  vi.stubGlobal('print', imprimir)
  const informe = await abrirInforme()
  expect(document.title).toBe('Informe Norte 2025-12-29')
  expect(document.querySelector<HTMLElement>('.lotes')!.hasAttribute('inert')).toBe(true)

  await userEvent.click(informe.getByRole('button', { name: 'Imprimir o guardar como PDF' }))
  expect(imprimir).toHaveBeenCalledOnce()

  await userEvent.click(informe.getByRole('button', { name: 'Volver al mapa' }))
  expect(screen.queryByRole('article')).toBeNull()
  expect(document.title).toBe('SatAg')
  expect(document.querySelector<HTMLElement>('.lotes')!.hasAttribute('inert')).toBe(false)
  expect(screen.getByRole<HTMLSelectElement>('combobox', { name: 'Fecha de la imagen' }).value).toBe('1')
})
