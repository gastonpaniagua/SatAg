import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { LatLngBounds, Map as MapaLeaflet } from 'leaflet'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { EN_CURSO, simularApi } from './apiDePrueba'
import { Establecimientos } from './Establecimientos'

const JUANITA = { id: 1, nombre: 'La Juanita', localidad: 'Arroyo Cabral' }
const OMBU = { id: 2, nombre: 'El Ombú', localidad: null }

/** Un cuadrado de 0,01 grados con su esquina sudoeste en (lon, lat). */
function lote(id: number, nombre: string, superficieHa: number, lon: number, lat: number) {
  const [este, norte] = [lon + 0.01, lat + 0.01]
  const anillo = [[lon, lat], [este, lat], [este, norte], [lon, norte], [lon, lat]]
  return { id, nombre, superficieHa, geometria: { type: 'Polygon', coordinates: [anillo] } }
}
const NORTE = lote(10, 'Norte', 87.5834, -63.41, -32.53)
const SUR = lote(11, 'Sur', 1204, -63.45, -32.6)
// Al elegir un lote se piden sus análisis: acá no hay ninguno.
const SIN_ANALISIS: Parameters<typeof simularApi>[0] = {
  'GET /api/lotes/10/solicitudes': [[200, []]],
  'GET /api/lotes/11/solicitudes': [[200, []]],
}

let encuadres: string[]

beforeEach(() => {
  // jsdom no calcula tamaños, y Leaflet necesita uno para encuadrar.
  vi.spyOn(HTMLElement.prototype, 'clientWidth', 'get').mockReturnValue(800)
  vi.spyOn(HTMLElement.prototype, 'clientHeight', 'get').mockReturnValue(600)
  encuadres = []
  const original = MapaLeaflet.prototype.fitBounds
  vi.spyOn(MapaLeaflet.prototype, 'fitBounds').mockImplementation(function (this: MapaLeaflet, caja, opciones) {
    if (caja instanceof LatLngBounds) {
      const lados = [caja.getWest(), caja.getSouth(), caja.getEast(), caja.getNorth()]
      encuadres.push(lados.map((lado) => lado.toFixed(2)).join())
    }
    return original.call(this, caja, opciones)
  })
})
afterEach(cleanup)

const boton = (nombre: RegExp) => screen.findByRole('button', { name: nombre })
const contornos = () => [...document.querySelectorAll('path.leaflet-interactive')]

test('muestra los lotes con su superficie y los encuadra a todos en el mapa', async () => {
  simularApi({ ...SIN_ANALISIS, 'GET /api/establecimientos': [[200, [JUANITA]]], 'GET /api/establecimientos/1/lotes': [[200, [NORTE, SUR]]] })
  render(<Establecimientos />)

  expect((await boton(/Norte/)).textContent).toBe('Norte87,58 ha')
  expect((await boton(/Sur/)).textContent).toBe('Sur1.204,00 ha')
  await waitFor(() => expect(contornos()).toHaveLength(2))
  expect(encuadres).toEqual(['-63.45,-32.60,-63.40,-32.52'])
})

test('al elegir un lote de la lista el mapa se centra en él, y al soltarlo vuelve a todos', async () => {
  simularApi({ ...SIN_ANALISIS, 'GET /api/establecimientos': [[200, [JUANITA]]], 'GET /api/establecimientos/1/lotes': [[200, [NORTE, SUR]]] })
  render(<Establecimientos />)
  const norte = await boton(/Norte/)

  await userEvent.click(norte)
  expect(norte.getAttribute('aria-pressed')).toBe('true')
  expect(contornos().map((c) => c.getAttribute('stroke-width'))).toEqual(['4', '3'])

  await userEvent.click(norte)
  expect(norte.getAttribute('aria-pressed')).toBe('false')
  expect(encuadres).toEqual(['-63.45,-32.60,-63.40,-32.52', '-63.41,-32.53,-63.40,-32.52', '-63.45,-32.60,-63.40,-32.52'])
})

test('también se elige tocando el lote en el mapa', async () => {
  simularApi({ ...SIN_ANALISIS, 'GET /api/establecimientos': [[200, [JUANITA]]], 'GET /api/establecimientos/1/lotes': [[200, [NORTE, SUR]]] })
  render(<Establecimientos />)
  const sur = await boton(/Sur/)

  await waitFor(() => expect(contornos()).toHaveLength(2))
  fireEvent.click(contornos()[1]!)

  await waitFor(() => expect(sur.getAttribute('aria-pressed')).toBe('true'))
  expect(encuadres.at(-1)).toBe('-63.45,-32.60,-63.44,-32.59')
})

test('al cambiar de establecimiento muestra solo los lotes del nuevo', async () => {
  simularApi({
    'GET /api/establecimientos': [[200, [JUANITA, OMBU]]],
    'GET /api/establecimientos/1/lotes': [[200, [NORTE]]],
    'GET /api/establecimientos/2/lotes': [[200, []]],
  })
  render(<Establecimientos />)
  await boton(/Norte/)
  const selector = screen.getByRole('combobox', { name: 'Establecimiento' })
  expect([...selector.children].map((o) => o.textContent)).toEqual(['La Juanita (Arroyo Cabral)', 'El Ombú'])

  await userEvent.selectOptions(selector, 'El Ombú')

  expect(screen.queryByRole('button', { name: /Norte/ })).toBeNull()
  await screen.findByText('Este establecimiento todavía no tiene lotes.')
  expect(contornos()).toHaveLength(0)
})

test('sin establecimientos pide cargar el primero, y después lo muestra', async () => {
  const pedidos = simularApi({
    'GET /api/establecimientos': [[200, []]],
    'POST /api/establecimientos': [[400, { detail: 'Hay datos inválidos', errores: { nombre: 'El nombre es obligatorio' } }], [201, OMBU]],
    'GET /api/establecimientos/2/lotes': [[200, []]],
  })
  render(<Establecimientos />)
  const guardar = await boton(/Guardar/)
  expect(screen.queryByRole('button', { name: 'Cancelar' })).toBeNull()

  await userEvent.click(guardar)
  const nombre = await screen.findByRole('textbox', { name: 'Nombre', description: 'El nombre es obligatorio' })
  await userEvent.type(nombre, 'El Ombú')
  await userEvent.click(guardar)

  expect((await screen.findByRole<HTMLSelectElement>('combobox')).value).toBe('2')
  expect(pedidos['POST /api/establecimientos']?.[1]?.cuerpo).toEqual({ nombre: 'El Ombú', localidad: '' })
})

test('agregar otro lo deja elegido, y cancelar vuelve al que estaba', async () => {
  simularApi({
    'GET /api/establecimientos': [[200, [JUANITA]]],
    'POST /api/establecimientos': [[201, OMBU]],
    'GET /api/establecimientos/1/lotes': [[200, [NORTE]]],
    'GET /api/establecimientos/2/lotes': [[200, []]],
  })
  render(<Establecimientos />)

  await userEvent.click(await boton(/Agregar otro/))
  await userEvent.click(await boton(/Cancelar/))
  expect((await screen.findByRole<HTMLSelectElement>('combobox')).value).toBe('1')

  await userEvent.click(await boton(/Agregar otro/))
  await userEvent.type(screen.getByLabelText('Nombre'), 'El Ombú')
  await userEvent.click(await boton(/Guardar/))
  expect((await screen.findByRole<HTMLSelectElement>('combobox')).value).toBe('2')
})

test('si fallan los lotes avisa, no dice que está vacío, y permite reintentar', async () => {
  simularApi({
    'GET /api/establecimientos': [[200, [JUANITA]]],
    'GET /api/establecimientos/1/lotes': [[500, { detail: 'Falló el servidor' }], [200, [NORTE]]],
  })
  render(<Establecimientos />)

  expect((await screen.findByRole('alert')).textContent).toBe('Falló el servidor')
  expect(screen.queryByText(/todavía no tiene lotes/)).toBeNull()

  await userEvent.click(await boton(/Reintentar/))
  await boton(/Norte/)
  expect(screen.queryByRole('alert')).toBeNull()
})

test('mientras carga no muestra los lotes de otro establecimiento ni un error viejo', async () => {
  simularApi({
    'GET /api/establecimientos': [[200, [JUANITA, OMBU]]],
    'GET /api/establecimientos/1/lotes': [[200, [NORTE]]],
    'GET /api/establecimientos/2/lotes': [[500, { detail: 'Falló el servidor' }], EN_CURSO],
  })
  render(<Establecimientos />)
  await boton(/Norte/)

  await userEvent.selectOptions(screen.getByRole('combobox'), 'El Ombú')
  await screen.findByRole('alert')
  expect(screen.queryByRole('button', { name: /Norte/ })).toBeNull()

  await userEvent.click(await boton(/Reintentar/))
  expect(screen.getByRole('status').textContent).toBe('Cargando…')
  expect(screen.queryByRole('alert')).toBeNull()
})

test('empieza con la imagen satelital y permite cambiar al mapa, cada fondo con su atribución', async () => {
  simularApi({ 'GET /api/establecimientos': [[200, [JUANITA]]], 'GET /api/establecimientos/1/lotes': [[200, []]] })
  render(<Establecimientos />)
  await screen.findByText(/todavía no tiene lotes/)
  const atribucion = () => document.querySelector('.leaflet-control-attribution')?.textContent
  expect(atribucion()).toContain('EOxCloudless by EOX IT Services GmbH (Contains modified Copernicus Sentinel data 2025)')

  fireEvent.click(screen.getByLabelText('Mapa'))

  await waitFor(() => expect(atribucion()).toContain('OpenStreetMap'))
  expect(atribucion()).not.toContain('EOxCloudless')
})
