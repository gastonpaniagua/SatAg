import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { simularApi } from './apiDePrueba'
import type { Solicitud } from './api'
import { Solicitudes } from './Solicitudes'

const LISTA = 'GET /api/lotes/10/solicitudes'
const PEDIR = 'POST /api/lotes/10/solicitudes'
const SIN_RESULTADOS: Parameters<typeof simularApi>[0] = { 'GET /api/lotes/10/analisis': [[200, []]] }

function solicitud(cambios: Partial<Solicitud>): Solicitud {
  const base = { id: 1, desde: '2026-01-05', hasta: '2026-02-28', errorMensaje: null, imagenes: 0, imagenesTerminadas: 0 }
  return { ...base, estado: 'pendiente', ...cambios }
}

beforeEach(() => {
  vi.useFakeTimers()
  // En Córdoba todavía es 9 de marzo; en UTC ya es 10.
  vi.setSystemTime('2026-03-10T01:00:00Z')
})
afterEach(() => {
  cleanup()
  vi.useRealTimers()
})

const avanzar = (ms: number) => act(() => vi.advanceTimersByTimeAsync(ms))
const pedidos = () => screen.queryAllByRole('listitem').map((item) => item.textContent)

async function mostrar() {
  render(<Solicitudes loteId={10} alInformar={() => {}} alMostrar={() => {}} />)
  await avanzar(0)
}

async function pedir() {
  fireEvent.click(screen.getByRole('button', { name: 'Pedir análisis' }))
  await avanzar(0)
}

test('propone los últimos 90 días en UTC, y al pedir muestra el pedido nuevo', async () => {
  const enviados = simularApi({ ...SIN_RESULTADOS, [LISTA]: [[200, []], [200, [solicitud({})]]], [PEDIR]: [[201, solicitud({})]] })
  await mostrar()
  expect(pedidos()).toEqual([])

  await pedir()

  expect(enviados[PEDIR]?.[0]?.cuerpo).toEqual({ desde: '2025-12-10', hasta: '2026-03-10' })
  expect(pedidos()).toEqual(['05/01/2026 al 28/02/2026En espera'])
})

test('sigue el avance hasta terminar y después deja de consultar', async () => {
  const enviados = simularApi({
    ...SIN_RESULTADOS,
    [LISTA]: [
      [200, [solicitud({})]],
      [200, [solicitud({ estado: 'en_proceso' })]],
      [200, [solicitud({ estado: 'hecha', imagenes: 4, imagenesTerminadas: 1 })]],
      [200, [solicitud({ estado: 'hecha', imagenes: 4, imagenesTerminadas: 4 })]],
    ],
  })
  await mostrar()
  expect(pedidos()[0]).toContain('En espera')

  await avanzar(5000)
  expect(pedidos()[0]).toContain('Buscando imágenes')

  await avanzar(5000)
  expect(pedidos()[0]).toContain('Analizando: 1 de 4')
  const barra = screen.getByRole<HTMLProgressElement>('progressbar', { name: 'Avance' })
  expect([barra.value, barra.max]).toEqual([1, 4])

  await avanzar(5000)
  expect(pedidos()[0]).toContain('Listo: 4 imágenes revisadas')

  await avanzar(60_000)
  expect(enviados[LISTA]).toHaveLength(4)
})

test('una consulta que falla avisa, conserva lo que se veía y sigue intentando', async () => {
  simularApi({
    ...SIN_RESULTADOS,
    [LISTA]: [
      [200, [solicitud({})]],
      [500, { detail: 'Falló el servidor' }],
      [500, { detail: 'Falló el servidor' }],
      [200, [solicitud({ estado: 'hecha', imagenes: 1, imagenesTerminadas: 1 })]],
    ],
  })
  await mostrar()

  await avanzar(5000)
  expect(screen.getByRole('alert').textContent).toBe('Falló el servidor')
  expect(pedidos()[0]).toContain('En espera')

  await avanzar(5000)
  await avanzar(5000)
  expect(screen.queryByRole('alert')).toBeNull()
  expect(pedidos()[0]).toContain('Listo: 1 imagen revisada')
})

test('distingue un pedido sin imágenes de uno con error, y no los sigue consultando', async () => {
  const enviados = simularApi({
    ...SIN_RESULTADOS,
    [LISTA]: [[200, [solicitud({ id: 2, estado: 'sin_imagenes' }), solicitud({ estado: 'error', errorMensaje: 'No se pudo completar' })]]],
  })
  await mostrar()

  expect(pedidos()).toEqual([
    '05/01/2026 al 28/02/2026No hay imágenes en esas fechas',
    '05/01/2026 al 28/02/2026No se pudo completar',
  ])
  await avanzar(60_000)
  expect(enviados[LISTA]).toHaveLength(1)
})

test('si las fechas no sirven, muestra el motivo en su campo y permite corregir', async () => {
  const enviados = simularApi({
    ...SIN_RESULTADOS,
    [LISTA]: [[200, []]],
    [PEDIR]: [[400, { detail: 'Hay datos inválidos', errores: { hasta: 'La fecha final es obligatoria' } }], [201, solicitud({})]],
  })
  await mostrar()
  const hasta = screen.getByLabelText('Hasta')
  fireEvent.change(hasta, { target: { value: '' } })

  await pedir()
  expect(enviados[PEDIR]?.[0]?.cuerpo).toEqual({ desde: '2025-12-10' })
  expect(document.getElementById(hasta.getAttribute('aria-describedby')!)?.textContent).toBe('La fecha final es obligatoria')

  fireEvent.change(hasta, { target: { value: '2026-02-01' } })
  await pedir()
  expect(enviados[PEDIR]?.[1]?.cuerpo).toEqual({ desde: '2025-12-10', hasta: '2026-02-01' })
  expect(screen.queryByRole('alert')).toBeNull()
})

test('al cerrar deja de consultar', async () => {
  const enviados = simularApi({ ...SIN_RESULTADOS, [LISTA]: [[200, [solicitud({})]]] })
  await mostrar()
  expect(vi.getTimerCount()).toBeGreaterThan(0)
  cleanup()
  expect(vi.getTimerCount()).toBe(0)
  await avanzar(60_000)
  expect(enviados[LISTA]).toHaveLength(1)
})
