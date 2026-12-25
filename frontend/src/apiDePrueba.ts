import { vi } from 'vitest'

export interface Pedido {
  ruta: string
  token: string | null
  tipo: string | null
  cuerpo: unknown
}

/** Un pedido que nunca termina, para ver qué se muestra mientras tanto. */
export const EN_CURSO = 'en curso'

type Respuesta = [estado: number, cuerpo?: unknown] | typeof EN_CURSO

/**
 * Reemplaza fetch por respuestas fijas, en orden, para cada "MÉTODO /ruta". La última se repite.
 * Un pedido no previsto falla. Devuelve los pedidos que recibió.
 */
export function simularApi(respuestas: Record<string, Respuesta[]>): Record<string, Pedido[]> {
  const pedidos: Record<string, Pedido[]> = {}
  vi.stubGlobal('fetch', async (ruta: string, opciones: RequestInit) => {
    const clave = `${opciones.method} ${ruta}`
    const cola = respuestas[clave]
    if (!cola) {
      throw new Error(`Pedido no previsto: ${clave}`)
    }
    const encabezados = new Headers(opciones.headers)
    const cuerpo = opciones.body
    ;(pedidos[clave] ??= []).push({
      ruta,
      token: encabezados.get('X-XSRF-TOKEN'),
      tipo: encabezados.get('Content-Type'),
      cuerpo: cuerpo instanceof URLSearchParams ? Object.fromEntries(cuerpo) : cuerpo && JSON.parse(String(cuerpo)),
    })
    const proxima = cola.length > 1 ? cola.shift()! : cola[0]!
    if (proxima === EN_CURSO) {
      return new Promise<Response>(() => {})
    }
    const [estado, respuesta] = proxima
    return new Response(respuesta === undefined ? null : JSON.stringify(respuesta), { status: estado })
  })
  return pedidos
}
