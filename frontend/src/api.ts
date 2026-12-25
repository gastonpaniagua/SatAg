export interface Usuario {
  id: number
  email: string
  nombre: string
}

/** Respuesta de error de la API, con el motivo de cada campo cuando los datos son inválidos. */
export class ErrorApi extends Error {
  readonly estado: number
  readonly errores: Record<string, string>

  constructor(estado: number, mensaje: string, errores: Record<string, string> = {}) {
    super(mensaje)
    this.estado = estado
    this.errores = errores
  }
}

const SIN_CONEXION = 'No se pudo conectar con el servidor. Probá de nuevo en un rato.'

/** Texto para mostrarle al usuario ante cualquier falla. */
export function mensajeDe(error: unknown): string {
  return error instanceof ErrorApi ? error.message : 'Ocurrió un error inesperado.'
}

function tokenCsrf(): string {
  const cookie = document.cookie.split('; ').find((c) => c.startsWith('XSRF-TOKEN='))
  return cookie ? decodeURIComponent(cookie.slice('XSRF-TOKEN='.length)) : ''
}

async function pedir(metodo: string, ruta: string, cuerpo?: object): Promise<unknown> {
  const encabezados: Record<string, string> = {}
  if (metodo !== 'GET') {
    encabezados['X-XSRF-TOKEN'] = tokenCsrf()
  }
  // Un formulario (URLSearchParams) lleva su propio tipo, que pone el navegador.
  const esFormulario = cuerpo instanceof URLSearchParams
  if (cuerpo && !esFormulario) {
    encabezados['Content-Type'] = 'application/json'
  }

  let respuesta: Response
  try {
    respuesta = await fetch(ruta, {
      method: metodo,
      headers: encabezados,
      body: esFormulario ? cuerpo : cuerpo && JSON.stringify(cuerpo),
    })
  } catch {
    throw new ErrorApi(0, SIN_CONEXION)
  }
  if (!respuesta.ok) {
    throw await leerError(respuesta)
  }
  return respuesta.status === 204 ? undefined : respuesta.json()
}

async function leerError(respuesta: Response): Promise<ErrorApi> {
  // El cuerpo puede faltar o no ser JSON, por ejemplo si responde un servidor intermedio.
  const problema = await respuesta.json().catch(() => ({}))
  return new ErrorApi(respuesta.status, problema.detail ?? SIN_CONEXION, problema.errores)
}

/** Quién inició sesión, o null. También trae el token CSRF, que cambia al entrar y al salir. */
export async function usuarioActual(): Promise<Usuario | null> {
  try {
    return (await pedir('GET', '/api/sesion')) as Usuario
  } catch (error) {
    if (error instanceof ErrorApi && error.estado === 401) {
      return null
    }
    throw error
  }
}

export async function entrar(email: string, password: string): Promise<Usuario | null> {
  await pedir('POST', '/api/sesion', new URLSearchParams({ email, password }))
  return usuarioActual()
}

export async function registrarse(nombre: string, email: string, password: string): Promise<Usuario | null> {
  await pedir('POST', '/api/usuarios', { nombre, email, password })
  return entrar(email, password)
}

export async function salir(): Promise<Usuario | null> {
  await pedir('DELETE', '/api/sesion')
  return usuarioActual()
}
