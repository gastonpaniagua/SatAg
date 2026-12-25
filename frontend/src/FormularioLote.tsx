import { useState, type FormEvent } from 'react'
import { crearLote, editarLote, ErrorApi, mensajeDe, type Lote, type Poligono } from './api'
import { Campo } from './Campo'

export interface Edicion {
  /** El lote que se edita; sin él, es uno nuevo. */
  lote?: Lote
  geometria?: Poligono
  /** Aumenta cada vez que se vuelve a dibujar desde cero. */
  trazo: number
}

interface Props {
  establecimientoId: number
  edicion: Edicion
  alRedibujar: () => void
  alGuardar: (lote: Lote) => void
  alCancelar: () => void
}

export function FormularioLote({ establecimientoId, edicion, alRedibujar, alGuardar, alCancelar }: Props) {
  const { lote, geometria } = edicion
  const [error, setError] = useState<unknown>()
  const [enviando, setEnviando] = useState(false)
  const errores = error instanceof ErrorApi ? error.errores : {}

  async function enviar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    const nombre = String(new FormData(evento.currentTarget).get('nombre'))
    setError(undefined)
    setEnviando(true)
    try {
      alGuardar(await (lote ? editarLote(lote.id, nombre, geometria) : crearLote(establecimientoId, nombre, geometria)))
    } catch (e) {
      setError(e)
      setEnviando(false)
    }
  }

  return (
    <form className="tarjeta" onSubmit={enviar} noValidate>
      <h1>{lote ? 'Editar lote' : 'Nuevo lote'}</h1>
      <p>
        {geometria
          ? 'Arrastrá los puntos para corregir el borde. Con clic derecho sobre un punto, lo quitás.'
          : 'Acercá el mapa y hacé clic en cada esquina del lote. Para cerrarlo, hacé clic en el primer punto.'}
      </p>
      {error !== undefined && <p role="alert">{mensajeDe(error)}</p>}
      {errores.geometria && <p className="error">{errores.geometria}</p>}
      <Campo nombre="nombre" etiqueta="Nombre" defaultValue={lote?.nombre} error={errores.nombre} />
      {lote && geometria !== lote.geometria && (
        <p className="aviso" role="status">
          Cambiaste el borde: al guardar se borran los análisis hechos con el anterior.
        </p>
      )}
      <button disabled={enviando}>Guardar</button>
      {geometria && (
        <button type="button" className="secundario" onClick={alRedibujar} disabled={enviando}>
          Dibujar de nuevo
        </button>
      )}
      <button type="button" className="secundario" onClick={alCancelar} disabled={enviando}>
        Cancelar
      </button>
    </form>
  )
}
