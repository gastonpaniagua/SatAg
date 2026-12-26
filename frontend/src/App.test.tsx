import { act, cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { App } from './App'
import { EN_CURSO, simularApi } from './apiDePrueba'

const ANA = { id: 1, email: 'ana@campo.com', nombre: 'Ana' }
// Al entrar se piden los establecimientos: acá no hay ninguno.
const CAMPOS: Parameters<typeof simularApi>[0] = { 'GET /api/establecimientos': [[200, []]] }

beforeEach(() => {
  document.cookie = 'otra=1'
  document.cookie = 'XSRF-TOKEN=token%2B1'
})
afterEach(() => {
  cleanup()
  vi.useRealTimers()
})

async function completar(campos: Record<string, string>) {
  for (const [etiqueta, valor] of Object.entries(campos)) {
    await userEvent.type(await screen.findByLabelText(etiqueta), valor)
  }
}

test('con la sesión abierta muestra al usuario sin pedir que entre', async () => {
  simularApi({ ...CAMPOS, 'GET /api/sesion': [[200, ANA]] })
  render(<App />)

  expect(screen.getByRole('status').textContent).toBe('Cargando…')
  await screen.findByText('Ana')
  expect(screen.queryByLabelText('Email')).toBeNull()
})

test('entra con email y contraseña, como formulario y con el token CSRF', async () => {
  const pedidos = simularApi({ ...CAMPOS, 'GET /api/sesion': [[401], [200, ANA]], 'POST /api/sesion': [[204]] })
  render(<App />)

  await completar({ Email: 'ana@campo.com', Contraseña: 'clave & rara' })
  await userEvent.click(screen.getByRole('button', { name: 'Entrar' }))

  await screen.findByText('Ana')
  expect(pedidos['POST /api/sesion']).toEqual([
    { ruta: '/api/sesion', token: 'token+1', tipo: null, cuerpo: { email: 'ana@campo.com', password: 'clave & rara' } },
  ])
})

test('mientras entra lo muestra en el botón y no deja enviar de nuevo', async () => {
  simularApi({ 'GET /api/sesion': [[401]], 'POST /api/sesion': [EN_CURSO] })
  render(<App />)
  await userEvent.click(await screen.findByRole('button', { name: 'Entrar' }))

  expect(screen.getByRole<HTMLButtonElement>('button', { name: 'Un momento…' }).disabled).toBe(true)
})

test('con la contraseña incorrecta avisa y deja volver a intentar', async () => {
  simularApi({
    ...CAMPOS, 'GET /api/sesion': [[401], [200, ANA]],
    'POST /api/sesion': [[401, { detail: 'Email o contraseña incorrectos' }], [204]],
  })
  render(<App />)
  await completar({ Email: 'ana@campo.com', Contraseña: 'mala' })
  await userEvent.click(screen.getByRole('button', { name: 'Entrar' }))

  expect((await screen.findByRole('alert')).textContent).toBe('Email o contraseña incorrectos')

  await userEvent.click(screen.getByRole('button', { name: 'Entrar' }))
  await screen.findByText('Ana')
})

test('crea una cuenta y entra directamente', async () => {
  const pedidos = simularApi({
    ...CAMPOS, 'GET /api/sesion': [[401], [200, ANA]],
    'POST /api/usuarios': [[201, ANA]],
    'POST /api/sesion': [[204]],
  })
  render(<App />)
  await userEvent.click(await screen.findByRole('button', { name: 'Crear una cuenta nueva' }))
  await completar({ Nombre: 'Ana', Email: 'ana@campo.com', Contraseña: 'clave-larga' })
  await userEvent.click(screen.getByRole('button', { name: 'Crear cuenta' }))

  await screen.findByText('Ana')
  expect(pedidos['POST /api/usuarios']).toEqual([
    {
      ruta: '/api/usuarios',
      token: 'token+1',
      tipo: 'application/json',
      cuerpo: { nombre: 'Ana', email: 'ana@campo.com', password: 'clave-larga' },
    },
  ])
  expect(pedidos['POST /api/sesion']?.[0]?.cuerpo).toEqual({ email: 'ana@campo.com', password: 'clave-larga' })
})

test('muestra cada error junto a su campo, y los borra al cambiar de formulario', async () => {
  simularApi({
    'GET /api/sesion': [[401]],
    'POST /api/usuarios': [[400, { detail: 'Hay datos inválidos', errores: { email: 'El email no es válido' } }]],
  })
  render(<App />)
  await userEvent.click(await screen.findByRole('button', { name: 'Crear una cuenta nueva' }))
  await userEvent.click(screen.getByRole('button', { name: 'Crear cuenta' }))

  const email = await screen.findByRole('textbox', { name: 'Email', description: 'El email no es válido' })
  expect(email.getAttribute('aria-invalid')).toBe('true')
  expect(screen.getByLabelText('Contraseña').getAttribute('aria-invalid')).toBe('false')

  await userEvent.click(screen.getByRole('button', { name: 'Ya tengo cuenta' }))
  expect(screen.queryByText('El email no es válido')).toBeNull()
  expect(screen.queryByRole('alert')).toBeNull()
})

test('al salir vuelve a la pantalla de entrada y renueva el token', async () => {
  const pedidos = simularApi({ ...CAMPOS, 'GET /api/sesion': [[200, ANA], [401]], 'DELETE /api/sesion': [[204]] })
  render(<App />)
  await userEvent.click(await screen.findByRole('button', { name: 'Salir' }))

  await screen.findByRole('button', { name: 'Entrar' })
  expect(pedidos['DELETE /api/sesion']?.[0]?.token).toBe('token+1')
  expect(pedidos['GET /api/sesion']).toHaveLength(2)
})

test('si no puede salir, avisa y la sesión sigue abierta', async () => {
  simularApi({ ...CAMPOS, 'GET /api/sesion': [[200, ANA]], 'DELETE /api/sesion': [[500, { detail: 'Falló el servidor' }]] })
  render(<App />)
  await userEvent.click(await screen.findByRole('button', { name: 'Salir' }))

  expect((await screen.findByRole('alert')).textContent).toBe('Falló el servidor')
  screen.getByText('Ana')
})

test('sin conexión no muestra el formulario: avisa y permite reintentar', async () => {
  vi.stubGlobal('fetch', () => Promise.reject(new TypeError('Failed to fetch')))
  render(<App />)

  expect((await screen.findByRole('alert')).textContent).toContain('No se pudo conectar')
  expect(screen.queryByLabelText('Email')).toBeNull()

  simularApi({ ...CAMPOS, 'GET /api/sesion': [[200, ANA]] })
  await userEvent.click(screen.getByRole('button', { name: 'Reintentar' }))
  await screen.findByText('Ana')
})

// En estos tests el reloj es simulado: nadie espera de verdad.
async function pasan(segundos: number) {
  await act(() => vi.advanceTimersByTimeAsync(segundos * 1000))
}

test('si el servidor tarda en contestar, explica que está arrancando', async () => {
  vi.useFakeTimers()
  simularApi({ 'GET /api/sesion': [EN_CURSO] })
  render(<App />)

  await pasan(3)
  expect(screen.getByRole('status').textContent).toBe('Cargando…')
  await pasan(2)
  expect(screen.getByRole('status').textContent).toContain('El servidor está arrancando')
})

test.each([
  ['502 sin cuerpo', [502]],
  ['503 sin cuerpo', [503]],
  ['504 sin cuerpo', [504]],
  ['200 con la página de espera del hosting', [200]],
] satisfies [string, [number]][])('mientras la API arranca (%s) insiste sola hasta entrar', async (_, respuesta) => {
  vi.useFakeTimers()
  const pedidos = simularApi({ ...CAMPOS, 'GET /api/sesion': [respuesta, respuesta, [200, ANA]] })
  render(<App />)

  await pasan(9)
  screen.getByText(/El servidor está arrancando/)
  expect(pedidos['GET /api/sesion']).toHaveLength(2) // con pausas: no lo bombardea
  await pasan(2)
  screen.getByText('Ana')
})

test('si la API no arranca nunca, deja de insistir y avisa', async () => {
  vi.useFakeTimers()
  const pedidos = simularApi({ 'GET /api/sesion': [[502]] })
  render(<App />)

  await pasan(4 * 60)
  expect(screen.queryByRole('alert')).toBeNull()
  await pasan(2 * 60)
  expect(screen.getByRole('alert').textContent).toContain('No se pudo conectar')
  const cantidad = pedidos['GET /api/sesion']!.length
  await pasan(60)
  expect(pedidos['GET /api/sesion']).toHaveLength(cantidad)
})

test('una falla propia de la API se muestra enseguida, sin insistir', async () => {
  vi.useFakeTimers()
  simularApi({ 'GET /api/sesion': [[500, { detail: 'Falló el servidor' }]] })
  render(<App />)

  await pasan(0)
  expect(screen.getByRole('alert').textContent).toBe('Falló el servidor')
})

test('si la sesión vence, lo explica y al volver a entrar no repite el aviso', async () => {
  simularApi({
    'GET /api/sesion': [[200, ANA], [200, ANA], [401]],
    'GET /api/establecimientos': [[401], [200, []]],
    'POST /api/sesion': [[204]],
    'DELETE /api/sesion': [[204]],
  })
  render(<App />)

  expect((await screen.findByRole('alert')).textContent).toBe('Tu sesión venció. Volvé a entrar.')
  await completar({ Email: 'ana@campo.com', Contraseña: 'clave-larga' })
  await userEvent.click(screen.getByRole('button', { name: 'Entrar' }))
  await userEvent.click(await screen.findByRole('button', { name: 'Salir' }))

  await screen.findByRole('button', { name: 'Entrar' })
  expect(screen.queryByRole('alert')).toBeNull()
})
