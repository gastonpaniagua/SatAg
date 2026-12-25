import { useState, type FormEvent } from 'react'
import { crearEstablecimiento, ErrorApi, mensajeDe, type Establecimiento } from './api'
import { Campo } from './Campo'

interface Props {
  alCrear: (nuevo: Establecimiento) => void
  /** Sin esta función no se muestra "Cancelar": es el primero y no hay a dónde volver. */
  alCancelar?: () => void
}

export function NuevoEstablecimiento({ alCrear, alCancelar }: Props) {
  const [error, setError] = useState<unknown>()
  const [enviando, setEnviando] = useState(false)
  const errores = error instanceof ErrorApi ? error.errores : {}

  async function enviar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    const datos = new FormData(evento.currentTarget)
    setError(undefined)
    setEnviando(true)
    try {
      alCrear(await crearEstablecimiento(String(datos.get('nombre')), String(datos.get('localidad'))))
    } catch (e) {
      setError(e)
      setEnviando(false)
    }
  }

  return (
    <form className="tarjeta" onSubmit={enviar} noValidate>
      <h1>Nuevo establecimiento</h1>
      {!alCancelar && <p>Para empezar, cargá el campo donde están tus lotes.</p>}
      {error !== undefined && <p role="alert">{mensajeDe(error)}</p>}
      <Campo nombre="nombre" etiqueta="Nombre" error={errores.nombre} />
      <Campo nombre="localidad" etiqueta="Localidad (opcional)" error={errores.localidad} />
      <button disabled={enviando}>Guardar</button>
      {alCancelar && (
        <button type="button" className="secundario" onClick={alCancelar} disabled={enviando}>
          Cancelar
        </button>
      )}
    </form>
  )
}
