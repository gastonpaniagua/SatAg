import { useCallback, useState, type ReactNode } from 'react'
import { listarLotes } from './api'
import { EstadoCarga } from './EstadoCarga'
import { Mapa } from './Mapa'
import { useCarga } from './useCarga'

const HECTAREAS = new Intl.NumberFormat('es-AR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })

/** Lista y mapa de los lotes de un establecimiento. 'children' va arriba de la lista. */
export function Lotes({ establecimientoId, children }: { establecimientoId: number; children: ReactNode }) {
  const cargar = useCallback(() => listarLotes(establecimientoId), [establecimientoId])
  const { datos: lotes, error, reintentar } = useCarga(cargar)
  const [elegidoId, setElegidoId] = useState<number>()

  return (
    <div className="lotes">
      <section className="panel" aria-label="Lotes">
        {children}
        <h1>Lotes</h1>
        {!lotes && <EstadoCarga error={error} reintentar={reintentar} />}
        {lotes?.length === 0 && <p>Este establecimiento todavía no tiene lotes.</p>}
        <ul>
          {lotes?.map((lote) => (
            <li key={lote.id}>
              <button
                className="opcion"
                aria-pressed={lote.id === elegidoId}
                onClick={() => setElegidoId(lote.id === elegidoId ? undefined : lote.id)}
              >
                <span>{lote.nombre}</span>
                <span>{HECTAREAS.format(lote.superficieHa)} ha</span>
              </button>
            </li>
          ))}
        </ul>
      </section>
      <Mapa lotes={lotes ?? []} elegidoId={elegidoId} alElegir={setElegidoId} />
    </div>
  )
}
