import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { LatLng, Map as MapaLeaflet } from 'leaflet'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { simularApi } from './apiDePrueba'
import { Lotes } from './Lotes'

const CUADRADO = { type: 'Polygon', coordinates: [[[-63.41, -32.53], [-63.4, -32.53], [-63.4, -32.52], [-63.41, -32.52], [-63.41, -32.53]]] }
const NORTE = { id: 10, nombre: 'Norte', superficieHa: 87.58, geometria: CUADRADO }
const SUR = { ...NORTE, id: 11, nombre: 'Sur' }
// Al elegir un lote se piden sus análisis: acá no hay ninguno.
const SIN_ANALISIS: Parameters<typeof simularApi>[0] = {
  'GET /api/lotes/10/solicitudes': [[200, []]],
  'GET /api/lotes/11/solicitudes': [[200, []]],
}
const LISTA = 'GET /api/establecimientos/1/lotes'
const CREAR = 'POST /api/establecimientos/1/lotes'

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
afterEach(cleanup)

const mostrar = () => render(<Lotes establecimiento={{ id: 1, nombre: 'La Juanita', localidad: 'Arroyo Cabral' }}>{null}</Lotes>)
const tocar = async (nombre: string | RegExp) => userEvent.click(await screen.findByRole('button', { name: nombre }))
const contornos = () => [...document.querySelectorAll('path.leaflet-interactive')]
const vertices = () => [...document.querySelectorAll('.marker-icon:not(.marker-icon-middle):not(.cursor-marker)')]

/** Marca los puntos [longitud, latitud] en el mapa y cierra tocando el primero. */
function dibujar(...puntos: [number, number][]) {
  act(() => {
    for (const [lon, lat] of puntos) {
      const latlng = new LatLng(lat, lon)
      const evento = { latlng, containerPoint: mapa.latLngToContainerPoint(latlng), originalEvent: new MouseEvent('click') }
      mapa.fire('mousemove', evento)
      mapa.fire('click', evento)
    }
  })
  fireEvent.click(vertices()[0]!)
}

test('dibuja un lote, lo guarda como GeoJSON cerrado y lo deja elegido en la lista', async () => {
  const pedidos = simularApi({ ...SIN_ANALISIS, [LISTA]: [[200, [SUR]]], [CREAR]: [[201, NORTE]] })
  mostrar()

  await tocar('Dibujar un lote')
  dibujar([-63.8, -32.6], [-63.2, -32.6], [-63.2, -32.123456789])
  await userEvent.type(screen.getByLabelText('Nombre'), 'Norte')
  await tocar('Guardar')

  expect((await screen.findByRole('button', { name: /Norte/ })).getAttribute('aria-pressed')).toBe('true')
  expect(within(screen.getByRole('list')).getAllByRole('button', { name: /ha$/ }).map((b) => b.textContent)).toEqual(['Norte87,58 ha', 'Sur87,58 ha'])
  expect(pedidos[CREAR]?.[0]?.cuerpo).toEqual({
    nombre: 'Norte',
    geometria: { type: 'Polygon', coordinates: [[[-63.8, -32.6], [-63.2, -32.6], [-63.2, -32.123457], [-63.8, -32.6]]] },
  })
})

test('explica por qué no se pudo guardar y conserva lo dibujado para corregirlo', async () => {
  const motivo = 'El polígono no es válido: sus lados se cruzan o se tocan'
  const pedidos = simularApi({ ...SIN_ANALISIS,
    [LISTA]: [[200, []]],
    [CREAR]: [[400, { detail: 'Hay datos inválidos', errores: { nombre: 'El nombre es obligatorio', geometria: motivo } }], [201, NORTE]],
  })
  mostrar()

  await tocar('Dibujar un lote')
  dibujar([-63.8, -32.6], [-63.2, -32.2], [-63.2, -32.6], [-63.8, -32.2])
  await tocar('Guardar')
  await screen.findByText(motivo)
  screen.getByRole('textbox', { name: 'Nombre', description: 'El nombre es obligatorio' })

  fireEvent.contextMenu(vertices()[3]!)
  await tocar('Guardar')
  await screen.findByRole('button', { name: /Norte/ })
  expect(pedidos[CREAR]?.[1]?.cuerpo).toMatchObject({
    geometria: { coordinates: [[[-63.8, -32.6], [-63.2, -32.2], [-63.2, -32.6], [-63.8, -32.6]]] },
  })
})

test('dibujar de nuevo descarta el trazo anterior', async () => {
  const pedidos = simularApi({ ...SIN_ANALISIS, [LISTA]: [[200, [NORTE]]], 'PUT /api/lotes/10': [[200, NORTE]] })
  mostrar()
  await tocar(/Norte/)
  await tocar('Editar')
  expect(vertices()).toHaveLength(4)

  await tocar('Dibujar de nuevo')
  expect(vertices()).toHaveLength(0)
  dibujar([-63.405, -32.525], [-63.402, -32.525], [-63.402, -32.522])
  await tocar('Guardar')

  await screen.findByRole('button', { name: /Norte/ })
  expect(pedidos['PUT /api/lotes/10']?.[0]?.cuerpo).toMatchObject({
    geometria: { coordinates: [[[-63.405, -32.525], [-63.402, -32.525], [-63.402, -32.522], [-63.405, -32.525]]] },
  })
})

test('cambiar solo el nombre devuelve el mismo polígono y no avisa nada', async () => {
  const pedidos = simularApi({ ...SIN_ANALISIS, [LISTA]: [[200, [NORTE, SUR]]], 'PUT /api/lotes/10': [[200, { ...NORTE, nombre: 'Zanjón' }]] })
  mostrar()
  await tocar(/Norte/)
  await tocar('Editar')

  const nombre = screen.getByLabelText<HTMLInputElement>('Nombre')
  expect(nombre.value).toBe('Norte')
  await userEvent.clear(nombre)
  await userEvent.type(nombre, 'Zanjón')
  expect(screen.queryByRole('status')).toBeNull()
  await tocar('Guardar')

  await screen.findByRole('button', { name: /Zanjón/ })
  expect(screen.getAllByRole('button', { name: /ha$/ }).map((b) => b.textContent)).toEqual(['Sur87,58 ha', 'Zanjón87,58 ha'])
  expect(pedidos['PUT /api/lotes/10']?.[0]?.cuerpo).toEqual({ nombre: 'Zanjón', geometria: CUADRADO })
})

test('al cambiar el borde avisa que se borran los análisis, y cancelar no guarda nada', async () => {
  simularApi({ ...SIN_ANALISIS, [LISTA]: [[200, [NORTE]]] })
  mostrar()
  await tocar(/Norte/)
  await tocar('Editar')

  // Se ve un solo contorno: el que se edita reemplaza al guardado.
  expect(contornos()).toHaveLength(1)
  fireEvent.contextMenu(vertices()[0]!)
  expect((await screen.findByRole('status')).textContent).toContain('se borran los análisis')

  await tocar('Cancelar')
  await screen.findByRole('button', { name: /Norte/ })
  expect(vertices()).toHaveLength(0)
  expect(contornos()).toHaveLength(1)
})

test('borrar pide confirmación y dice qué se pierde', async () => {
  const pedidos = simularApi({ ...SIN_ANALISIS, [LISTA]: [[200, [NORTE, SUR]]], 'DELETE /api/lotes/10': [[500, { detail: 'Falló el servidor' }], [204]] })
  mostrar()
  await tocar(/Norte/)
  await tocar('Borrar')
  screen.getByText('Se borran el lote y todos sus análisis. No se puede deshacer.')
  await tocar('Cancelar')
  expect(pedidos['DELETE /api/lotes/10']).toBeUndefined()

  await tocar('Borrar')
  await tocar('Sí, borrar')
  expect((await screen.findByRole('alert')).textContent).toBe('Falló el servidor')
  await tocar('Sí, borrar')
  await waitFor(() => expect(screen.queryByRole('button', { name: /Norte/ })).toBeNull())
  await screen.findByRole('button', { name: /Sur/ })
})

test('mientras se dibuja no se eligen otros lotes, y cancelar apaga el dibujo', async () => {
  simularApi({ ...SIN_ANALISIS, [LISTA]: [[200, [NORTE]]] })
  mostrar()
  await tocar('Dibujar un lote')

  expect(mapa.pm.globalDrawModeEnabled()).toBe(true)
  fireEvent.click(contornos()[0]!)
  await tocar('Cancelar')
  expect(mapa.pm.globalDrawModeEnabled()).toBe(false)

  expect((await screen.findByRole('button', { name: /Norte/ })).getAttribute('aria-pressed')).toBe('false')
})

test('la pantalla se puede cerrar a mitad de un dibujo', async () => {
  simularApi({ ...SIN_ANALISIS, [LISTA]: [[200, [NORTE]]] })
  const { unmount } = mostrar()
  await tocar(/Norte/)
  await tocar('Editar')
  unmount()

  const otra = mostrar()
  await tocar('Dibujar un lote')
  otra.unmount()
})
