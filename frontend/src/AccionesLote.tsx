import { useState } from 'react'
import { borrarLote, mensajeDe, type Lote } from './api'

interface Props {
  lote: Lote
  alEditar: () => void
  alBorrar: () => void
}

/** Editar o borrar el lote elegido. Borrar pide confirmación. */
export function AccionesLote({ lote, alEditar, alBorrar }: Props) {
  const [confirmando, setConfirmando] = useState(false)
  const [borrando, setBorrando] = useState(false)
  const [error, setError] = useState('')

  async function borrar() {
    setError('')
    setBorrando(true)
    try {
      await borrarLote(lote.id)
      alBorrar()
    } catch (e) {
      setError(mensajeDe(e))
      setBorrando(false)
    }
  }

  if (!confirmando) {
    return (
      <div className="lado-a-lado">
        <button className="secundario" onClick={alEditar}>
          Editar
        </button>
        <button className="secundario" onClick={() => setConfirmando(true)}>
          Borrar
        </button>
      </div>
    )
  }
  return (
    <div role="group" aria-label={`Borrar ${lote.nombre}`}>
      <p className="aviso">Se borran el lote y todos sus análisis. No se puede deshacer.</p>
      {error && <p role="alert">{error}</p>}
      <div className="lado-a-lado">
        <button className="peligro" onClick={borrar} disabled={borrando}>
          Sí, borrar
        </button>
        <button className="secundario" onClick={() => setConfirmando(false)} disabled={borrando}>
          Cancelar
        </button>
      </div>
    </div>
  )
}
