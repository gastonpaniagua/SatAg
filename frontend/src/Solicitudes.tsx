import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { ErrorApi, listarSolicitudes, mensajeDe, pedirAnalisis, type Solicitud } from './api'
import { Campo } from './Campo'
import { EstadoCarga } from './EstadoCarga'
import { fechaLegible } from './formato'
import type { DatosInforme } from './Informe'
import { Resultados, type Vista } from './Resultados'
import { useCarga } from './useCarga'

const CADA_MS = 5000
const DIA_MS = 24 * 60 * 60 * 1000

/** Fecha en UTC como AAAA-MM-DD, igual que las imágenes y la API. */
const fechaUtc = (ms: number) => new Date(ms).toISOString().slice(0, 10)

interface Props {
  loteId: number
  /** Recibe lo que hay que dibujar en el mapa, o undefined si no hay nada. */
  alMostrar: (vista?: Vista) => void
  alInformar: (datos: DatosInforme) => void
}

/** Pide análisis para un lote, muestra el avance de cada pedido y sus resultados. */
export function Solicitudes({ loteId, alMostrar, alInformar }: Props) {
  const cargar = useCallback(() => listarSolicitudes(loteId), [loteId])
  const { datos: solicitudes, error, reintentar } = useCarga(cargar)

  // Mientras algo esté en curso se vuelve a consultar, también si una consulta falló.
  const seguir = solicitudes?.some(enCurso) ?? false
  useEffect(() => {
    if (seguir) {
      const espera = setTimeout(reintentar, CADA_MS)
      return () => clearTimeout(espera)
    }
  }, [seguir, solicitudes, error, reintentar])

  const terminadas = solicitudes?.reduce((total, s) => total + s.imagenesTerminadas, 0) ?? 0

  return (
    <section className="solicitudes" aria-label="Análisis">
      <h2>Análisis</h2>
      <Formulario loteId={loteId} alPedir={reintentar} />
      {(!solicitudes || error) && <EstadoCarga error={error} reintentar={reintentar} />}
      {solicitudes && solicitudes.length > 0 && (
        <ul aria-label="Pedidos">
          {solicitudes.map((solicitud) => (
            <li key={solicitud.id}>
              {fechaLegible(solicitud.desde)} al {fechaLegible(solicitud.hasta)}
              <Avance solicitud={solicitud} />
            </li>
          ))}
        </ul>
      )}
      {terminadas > 0 && <Resultados loteId={loteId} version={terminadas} alMostrar={alMostrar} alInformar={alInformar} />}
    </section>
  )
}

function enCurso({ estado, imagenes, imagenesTerminadas }: Solicitud): boolean {
  return estado === 'pendiente' || estado === 'en_proceso' || (estado === 'hecha' && imagenesTerminadas < imagenes)
}

function Avance({ solicitud }: { solicitud: Solicitud }) {
  const { estado, errorMensaje, imagenes, imagenesTerminadas } = solicitud
  switch (estado) {
    case 'pendiente':
      return <p>En espera</p>
    case 'en_proceso':
      return <p>Buscando imágenes…</p>
    case 'sin_imagenes':
      return <p>No hay imágenes en esas fechas</p>
    case 'error':
      return <p className="error">{errorMensaje}</p>
    case 'hecha':
      if (!enCurso(solicitud)) {
        return <p>Listo: {imagenes === 1 ? '1 imagen revisada' : `${imagenes} imágenes revisadas`}</p>
      }
      return (
        <>
          <p>
            Analizando: {imagenesTerminadas} de {imagenes}
          </p>
          <progress aria-label="Avance" value={imagenesTerminadas} max={imagenes} />
        </>
      )
  }
}

function Formulario({ loteId, alPedir }: { loteId: number; alPedir: () => void }) {
  const [error, setError] = useState<unknown>()
  const [enviando, setEnviando] = useState(false)
  // Se propone el último trimestre.
  const [hoy] = useState(() => Date.now())
  const errores = error instanceof ErrorApi ? error.errores : {}

  async function enviar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    const datos = new FormData(evento.currentTarget)
    setError(undefined)
    setEnviando(true)
    try {
      await pedirAnalisis(loteId, String(datos.get('desde')), String(datos.get('hasta')))
      alPedir()
    } catch (e) {
      setError(e)
    } finally {
      setEnviando(false)
    }
  }

  return (
    <form onSubmit={enviar} noValidate>
      {error !== undefined && <p role="alert">{mensajeDe(error)}</p>}
      <div className="fechas">
        <Campo nombre="desde" etiqueta="Desde" type="date" defaultValue={fechaUtc(hoy - 90 * DIA_MS)} max={fechaUtc(hoy)} error={errores.desde} />
        <Campo nombre="hasta" etiqueta="Hasta" type="date" defaultValue={fechaUtc(hoy)} max={fechaUtc(hoy)} error={errores.hasta} />
      </div>
      <button disabled={enviando}>Pedir análisis</button>
    </form>
  )
}
