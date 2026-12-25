import { useState } from 'react'
import { listarEstablecimientos, type Establecimiento } from './api'
import { EstadoCarga } from './EstadoCarga'
import { Lotes } from './Lotes'
import { NuevoEstablecimiento } from './NuevoEstablecimiento'
import { useCarga } from './useCarga'

/** Elige un establecimiento y muestra sus lotes. */
export function Establecimientos() {
  const { datos: establecimientos, setDatos, error, reintentar } = useCarga(listarEstablecimientos)
  const [elegidoId, setElegidoId] = useState<number>()
  const [creando, setCreando] = useState(false)

  if (!establecimientos) {
    return (
      <div className="panel">
        <EstadoCarga error={error} reintentar={reintentar} />
      </div>
    )
  }

  function agregar(nuevo: Establecimiento) {
    setDatos([...establecimientos!, nuevo])
    setElegidoId(nuevo.id)
    setCreando(false)
  }

  const elegido = establecimientos.find((e) => e.id === elegidoId) ?? establecimientos[0]
  if (!elegido || creando) {
    return (
      <div className="panel">
        <NuevoEstablecimiento alCrear={agregar} alCancelar={elegido && (() => setCreando(false))} />
      </div>
    )
  }
  return (
    // key: al cambiar de establecimiento se empieza de cero, sin mostrar los lotes del anterior.
    <Lotes key={elegido.id} establecimientoId={elegido.id}>
      <label className="campo">
        Establecimiento
        <select value={elegido.id} onChange={(evento) => setElegidoId(Number(evento.target.value))}>
          {establecimientos.map((e) => (
            <option key={e.id} value={e.id}>
              {e.localidad ? `${e.nombre} (${e.localidad})` : e.nombre}
            </option>
          ))}
        </select>
      </label>
      <button className="enlace" onClick={() => setCreando(true)}>
        Agregar otro establecimiento
      </button>
    </Lotes>
  )
}
