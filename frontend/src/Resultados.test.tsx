import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { ImageOverlay, Map as MapaLeaflet } from 'leaflet'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { simularApi } from './apiDePrueba'
import type { Analisis, Solicitud, Zona } from './api'
import { Lotes } from './Lotes'

const CUADRADO = { type: 'Polygon' as const, coordinates: [[[-63.41, -32.53], [-63.4, -32.53], [-63.4, -32.52], [-63.41, -32.52], [-63.41, -32.53]] as [number, number][]] }
const LOTE = { id: 10, nombre: 'Norte', superficieHa: 87.58, geometria: CUADRADO }
const SUR = { ...LOTE, id: 11, nombre: 'Sur' }

const pedido = (terminadas: number, imagenes = terminadas): Solicitud => ({
  id: 1, desde: '2026-01-01', hasta: '2026-01-31', estado: 'hecha', errorMensaje: null, imagenes, imagenesTerminadas: terminadas,
})

function hecho(id: number, fecha: string, ndviMedia: number): Analisis {
  const resultado = {
    imagenId: `IMG_${id}`, adquiridaEn: `${fecha}T23:21:54Z`, porcentajeValido: 87.5, ndviMedia, ndviDesvio: 0.08,
    ndviP10: 0.61, ndviP50: 0.72, ndviP90: 0.85, zonas: 2, limitesMapa: { sur: -32.531, oeste: -63.411, norte: -32.519, este: -63.399 },
  }
  return { id, fecha, estado: 'hecho', resultado }
}
const ENERO_5 = hecho(1, '2026-01-05', 0.704)
const ENERO_10 = hecho(2, '2026-01-10', 0.756)
const NUBLADA: Analisis = { id: 3, fecha: '2026-01-15', estado: 'sin_datos', resultado: null }
const FALLIDA: Analisis = { id: 4, fecha: '2026-01-20', estado: 'error', resultado: null }

function zona(numero: number, tipo: 'baja' | 'alta', superficieHa: number, ndviMedia: number): Zona {
  return { type: 'Feature', properties: { numero, tipo, superficieHa, ndviMedia }, geometry: CUADRADO }
}
const zonas = (...features: Zona[]) => ({ type: 'FeatureCollection', features })

const BASE: Parameters<typeof simularApi>[0] = {
  'GET /api/establecimientos/1/lotes': [[200, [LOTE, SUR]]],
  'GET /api/lotes/10/solicitudes': [[200, [pedido(4)]]],
  'GET /api/lotes/11/solicitudes': [[200, []]],
  'GET /api/lotes/10/analisis': [[200, [ENERO_5, ENERO_10, NUBLADA, FALLIDA]]],
  'GET /api/analisis/1/zonas': [[200, zonas()]],
  'GET /api/analisis/2/zonas': [[200, zonas(zona(1, 'baja', 8.32, 0.562), zona(2, 'alta', 1.28, 0.823))]],
}

let mapa: MapaLeaflet

beforeEach(() => {
  // jsdom no calcula tamaños, y Leaflet necesita uno para encuadrar.
  vi.spyOn(HTMLElement.prototype, 'clientWidth', 'get').mockReturnValue(800)
  vi.spyOn(HTMLElement.prototype, 'clientHeight', 'get').mockReturnValue(600)
  const original = MapaLeaflet.prototype.fitBounds
  vi.spyOn(MapaLeaflet.prototype, 'fitBounds').mockImplementation(function (this: MapaLeaflet, ...datos) {
    mapa = this
    return original.apply(this, datos)
  })
})
afterEach(() => {
  cleanup()
  vi.useRealTimers()
})

async function elegirNorte() {
  render(<Lotes establecimiento={{ id: 1, nombre: 'La Juanita', localidad: 'Arroyo Cabral' }}>{null}</Lotes>)
  await userEvent.click(await screen.findByRole('button', { name: /Norte/ }))
}

/** Los mapas de NDVI dibujados, como [dirección, "oeste,sur,este,norte"]. */
function ndviEnElMapa() {
  const imagenes: [string, string][] = []
  mapa.eachLayer((capa) => {
    if (capa instanceof ImageOverlay) {
      imagenes.push([capa.getElement()!.getAttribute('src')!, capa.getBounds().toBBoxString()])
    }
  })
  return imagenes
}
// El mapa se actualiza un dibujo después que el panel: por eso lo que se mira en él va con waitFor.
const trazos = () => [...document.querySelectorAll('path[stroke="#d94801"], path[stroke="#08306b"]')]
const datos = () => [...document.querySelectorAll('dt')].map((dt) => `${dt.textContent}: ${dt.nextElementSibling?.textContent}`)

test('empieza por la fecha más reciente, con su NDVI, sus estadísticas y sus zonas', async () => {
  simularApi(BASE)
  await elegirNorte()

  const lista = await screen.findByRole('list', { name: 'Zonas' })
  expect(within(lista).getAllByRole('listitem').map((z) => z.textContent)).toEqual([
    'Zona 1: NDVI bajo, 8,32 ha, media 0,56',
    'Zona 2: NDVI alto, 1,28 ha, media 0,82',
  ])
  expect(screen.getByRole<HTMLSelectElement>('combobox', { name: 'Fecha de la imagen' }).selectedOptions[0]?.textContent).toBe('10/01/2026')
  await waitFor(() => expect(ndviEnElMapa()).toEqual([['/api/analisis/2/mapa', '-63.411,-32.531,-63.399,-32.519']]))
  await waitFor(() => expect(trazos()).toHaveLength(2))
  expect(trazos().map((t) => [t.getAttribute('stroke'), t.getAttribute('stroke-dasharray')])).toEqual([['#d94801', null], ['#08306b', '6 5']])
  expect(datos()).toEqual([
    'Media: 0,76', 'Mediana: 0,72', 'Desvío estándar: 0,08', 'Percentiles 10 y 90: 0,61 y 0,85',
    'Superficie sin nubes: 87,5 %', 'Hora de la imagen: 23:21 UTC',
  ])
})

test('muestra la escala, el aviso de que no diagnostica y la atribución', async () => {
  simularApi(BASE)
  await elegirNorte()

  await screen.findByText(/no diagnostica su causa/)
  screen.getByText('Contiene datos modificados de Copernicus Sentinel 2026. Imagen IMG_2')
  expect(document.querySelector('.escala-valores')?.textContent).toBe('0 o menos0,51')
  screen.getByText('Sin dato (nubes o sombras)')
})

test('al elegir otra fecha cambia todo lo que se ve', async () => {
  simularApi(BASE)
  await elegirNorte()
  const fechas = await screen.findByRole('combobox', { name: 'Fecha de la imagen' })
  expect([...fechas.children].map((o) => o.textContent)).toEqual(['05/01/2026', '10/01/2026'])

  await userEvent.selectOptions(fechas, '05/01/2026')

  await screen.findByText('No se encontraron.')
  await waitFor(() => expect(ndviEnElMapa().map(([direccion]) => direccion)).toEqual(['/api/analisis/1/mapa']))
  await waitFor(() => expect(trazos()).toHaveLength(0))
  expect(datos()[0]).toBe('Media: 0,70')
})

test('cuenta las imágenes sin resultado, también si no quedó ninguna', async () => {
  simularApi({ ...BASE, 'GET /api/lotes/10/analisis': [[200, [NUBLADA, FALLIDA]]] })
  await elegirNorte()

  await screen.findByText('Imágenes descartadas por nubes: 1')
  screen.getByText('Imágenes que no se pudieron analizar: 1')
  expect(screen.queryByRole('combobox', { name: 'Fecha de la imagen' })).toBeNull()
  await waitFor(() => expect(ndviEnElMapa()).toEqual([]))
})

test('al elegir otro lote o editar este, el NDVI sale del mapa', async () => {
  simularApi(BASE)
  await elegirNorte()
  await waitFor(() => expect(trazos()).toHaveLength(2))

  await userEvent.click(screen.getByRole('button', { name: /Sur/ }))
  await waitFor(() => expect(ndviEnElMapa()).toEqual([]))
  await waitFor(() => expect(trazos()).toHaveLength(0))

  await userEvent.click(screen.getByRole('button', { name: /Norte/ }))
  await screen.findByRole('list', { name: 'Zonas' })
  await waitFor(() => expect(ndviEnElMapa()).toHaveLength(1))
  await userEvent.click(screen.getByRole('button', { name: 'Editar' }))
  await waitFor(() => expect(ndviEnElMapa()).toEqual([]))
})

test('si fallan las zonas no dice que no hay, y permite reintentar', async () => {
  simularApi({ ...BASE, 'GET /api/analisis/2/zonas': [[500, { detail: 'Falló el servidor' }], [200, zonas()]] })
  await elegirNorte()

  expect((await screen.findByRole('alert')).textContent).toBe('Falló el servidor')
  expect(screen.queryByText('No se encontraron.')).toBeNull()
  await waitFor(() => expect(ndviEnElMapa()).toHaveLength(1))

  await userEvent.click(screen.getByRole('button', { name: 'Reintentar' }))
  await screen.findByText('No se encontraron.')
})

test('las imágenes que se terminan de analizar aparecen solas, sin perder la fecha elegida', async () => {
  simularApi({
    ...BASE,
    'GET /api/lotes/10/solicitudes': [[200, [pedido(1, 2)]], [200, [pedido(2)]]],
    'GET /api/lotes/10/analisis': [[200, [ENERO_5]], [200, [ENERO_5, ENERO_10]]],
  })
  vi.useFakeTimers()
  const avanzar = (ms: number) => act(() => vi.advanceTimersByTimeAsync(ms))
  render(<Lotes establecimiento={{ id: 1, nombre: 'La Juanita', localidad: 'Arroyo Cabral' }}>{null}</Lotes>)
  await avanzar(0)
  fireEvent.click(screen.getByRole('button', { name: /Norte/ }))
  await avanzar(0)
  await avanzar(0)
  const fechas = screen.getByRole<HTMLSelectElement>('combobox', { name: 'Fecha de la imagen' })
  expect(fechas.children).toHaveLength(1)
  fireEvent.change(fechas, { target: { value: '1' } })

  await avanzar(5000)
  await avanzar(0)

  expect(fechas.children).toHaveLength(2)
  expect(fechas.value).toBe('1')
})

test('el gráfico muestra solo las imágenes válidas, y al tocar un punto el mapa pasa a esa fecha', async () => {
  simularApi(BASE)
  await elegirNorte()
  await screen.findByRole('img', { name: 'NDVI medio de 2 fechas, del 05/01/2026 al 10/01/2026' })
  await waitFor(() => expect(ndviEnElMapa().map(([direccion]) => direccion)).toEqual(['/api/analisis/2/mapa']))

  fireEvent.click(document.querySelector('[data-fecha="2026-01-05"]')!)

  await screen.findByText('No se encontraron.')
  await waitFor(() => expect(ndviEnElMapa().map(([direccion]) => direccion)).toEqual(['/api/analisis/1/mapa']))
  expect(screen.getByRole<HTMLSelectElement>('combobox', { name: 'Fecha de la imagen' }).value).toBe('1')
})

test('con una sola imagen válida no hay gráfico', async () => {
  simularApi({ ...BASE, 'GET /api/lotes/10/analisis': [[200, [ENERO_10, NUBLADA]]] })
  await elegirNorte()

  await screen.findByRole('list', { name: 'Zonas' })
  expect(screen.queryByRole('img', { name: /NDVI medio/ })).toBeNull()
})
