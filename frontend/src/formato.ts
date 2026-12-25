const DECIMAL = new Intl.NumberFormat('es-AR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
const PORCENTAJE = new Intl.NumberFormat('es-AR', { maximumFractionDigits: 1 })

export const decimal = (valor: number) => DECIMAL.format(valor)
export const hectareas = (valor: number) => `${DECIMAL.format(valor)} ha`
export const porcentaje = (valor: number) => `${PORCENTAJE.format(valor)} %`

/** De AAAA-MM-DD a DD/MM/AAAA, sin pasar por la zona horaria del navegador. */
export const fechaLegible = (fecha: string) => fecha.split('-').reverse().join('/')

/** Hora UTC de un instante ISO 8601, como HH:MM. */
export const horaUtc = (instante: string) => new Date(instante).toISOString().slice(11, 16)
