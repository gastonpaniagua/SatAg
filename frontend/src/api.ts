export interface Usuario {
  id: number
  email: string
  nombre: string
}

export interface Establecimiento {
  id: number
  nombre: string
  localidad: string | null
}

/** Polígono GeoJSON: cada punto es [longitud, latitud]. */
export interface Poligono {
  type: 'Polygon'
  coordinates: [number, number][][]
}

export interface Lote {
  id: number
  nombre: string
  geometria: Poligono
  superficieHa: number
}

/** Un pedido de análisis. Las fechas van como AAAA-MM-DD, en UTC. */
export interface Solicitud {
  id: number
  desde: string
  hasta: string
  /** 'hecha' significa que ya se buscaron las imágenes: su análisis puede seguir en curso. */
  estado: 'pendiente' | 'en_proceso' | 'hecha' | 'sin_imagenes' | 'error'
  errorMensaje: string | null
  imagenes: number
  imagenesTerminadas: number
}

/** Lo que se midió en una imagen de un lote. */
export interface Resultado {
  imagenId: string
  adquiridaEn: string
  porcentajeValido: number
  ndviMedia: number
  ndviDesvio: number
  ndviP10: number
  ndviP50: number
  ndviP90: number
  zonas: number
  limitesMapa: { sur: number; oeste: number; norte: number; este: number }
}

export interface Analisis {
  id: number
  fecha: string
  /** 'sin_datos': las nubes no dejaron ver lo suficiente. */
  estado: 'pendiente' | 'en_proceso' | 'hecho' | 'sin_datos' | 'error'
  /** Solo si el estado es 'hecho'. */
  resultado: Resultado | null
}

export interface Zona {
  type: 'Feature'
  properties: { numero: number; tipo: 'baja' | 'alta'; superficieHa: number; ndviMedia: number }
  geometry: Poligono
}

export interface Zonas {
  type: 'FeatureCollection'
  features: Zona[]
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

/** Lo que responde un servidor intermedio (el del hosting o nginx) cuando la API todavía no atiende. */
const API_NO_DISPONIBLE = [502, 503, 504]

const SIN_CONEXION = 'No se pudo conectar con el servidor. Probá de nuevo en un rato.'

/** Texto para mostrarle al usuario ante cualquier falla. */
export function mensajeDe(error: unknown): string {
  return error instanceof ErrorApi ? error.message : 'Ocurrió un error inesperado.'
}

let avisarSesionVencida = () => {}

/** Registra qué hacer si la sesión vence mientras se usa la aplicación. */
export function alVencerSesion(accion: () => void) {
  avisarSesionVencida = accion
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
    // En /api/sesion, un 401 es una respuesta esperable: no hay sesión, o la contraseña es incorrecta.
    if (respuesta.status === 401 && ruta !== '/api/sesion') {
      avisarSesionVencida()
    }
    throw await leerError(respuesta)
  }
  if (respuesta.status === 204) {
    return undefined
  }
  // Un hosting puede contestar con su propia página, y estado 200, mientras despierta a la API.
  return respuesta.json().catch(() => {
    throw new ErrorApi(503, SIN_CONEXION)
  })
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

const REINTENTAR_CADA_MS = 5000
const ESPERA_MAXIMA_MS = 5 * 60 * 1000

/**
 * Como usuarioActual, pero si la API está arrancando insiste hasta que atienda: en el hosting gratuito se apaga
 * cuando nadie la usa. Es una consulta: repetirla no tiene efectos.
 */
export async function usuarioAlAbrir(): Promise<Usuario | null> {
  const limite = Date.now() + ESPERA_MAXIMA_MS
  for (;;) {
    try {
      return await usuarioActual()
    } catch (error) {
      const arrancando = error instanceof ErrorApi && API_NO_DISPONIBLE.includes(error.estado)
      if (!arrancando || Date.now() >= limite) {
        throw error
      }
      await new Promise((seguir) => setTimeout(seguir, REINTENTAR_CADA_MS))
    }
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

export async function listarEstablecimientos(): Promise<Establecimiento[]> {
  return (await pedir('GET', '/api/establecimientos')) as Establecimiento[]
}

export async function crearEstablecimiento(nombre: string, localidad: string): Promise<Establecimiento> {
  return (await pedir('POST', '/api/establecimientos', { nombre, localidad })) as Establecimiento
}

export async function listarLotes(establecimientoId: number): Promise<Lote[]> {
  return (await pedir('GET', `/api/establecimientos/${establecimientoId}/lotes`)) as Lote[]
}

export async function crearLote(establecimientoId: number, nombre: string, geometria?: Poligono): Promise<Lote> {
  return (await pedir('POST', `/api/establecimientos/${establecimientoId}/lotes`, { nombre, geometria })) as Lote
}

export async function editarLote(id: number, nombre: string, geometria?: Poligono): Promise<Lote> {
  return (await pedir('PUT', `/api/lotes/${id}`, { nombre, geometria })) as Lote
}

export async function borrarLote(id: number): Promise<void> {
  await pedir('DELETE', `/api/lotes/${id}`)
}

export async function listarSolicitudes(loteId: number): Promise<Solicitud[]> {
  return (await pedir('GET', `/api/lotes/${loteId}/solicitudes`)) as Solicitud[]
}

export async function pedirAnalisis(loteId: number, desde: string, hasta: string): Promise<void> {
  // Una fecha sin completar viaja vacía: se omite para que la API diga cuál falta.
  await pedir('POST', `/api/lotes/${loteId}/solicitudes`, { desde: desde || undefined, hasta: hasta || undefined })
}

export async function listarAnalisis(loteId: number): Promise<Analisis[]> {
  return (await pedir('GET', `/api/lotes/${loteId}/analisis`)) as Analisis[]
}

export async function listarZonas(analisisId: number): Promise<Zonas> {
  return (await pedir('GET', `/api/analisis/${analisisId}/zonas`)) as Zonas
}

export const urlDelMapa = (analisisId: number) => `/api/analisis/${analisisId}/mapa`
