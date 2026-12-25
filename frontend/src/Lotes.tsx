import { useCallback, useState, type ReactNode } from 'react'
import { AccionesLote } from './AccionesLote'
import { listarLotes, type Establecimiento, type Lote, type Poligono } from './api'
import { EstadoCarga } from './EstadoCarga'
import { FormularioLote, type Edicion } from './FormularioLote'
import { hectareas } from './formato'
import { Informe, type DatosInforme } from './Informe'
import { Mapa } from './Mapa'
import type { Vista } from './Resultados'
import { Solicitudes } from './Solicitudes'
import { useCarga } from './useCarga'

/** Lista y mapa de los lotes de un establecimiento. 'children' va arriba de la lista. */
export function Lotes({ establecimiento, children }: { establecimiento: Establecimiento; children: ReactNode }) {
  const establecimientoId = establecimiento.id
  const cargar = useCallback(() => listarLotes(establecimientoId), [establecimientoId])
  const { datos: lotes, setDatos, error, reintentar } = useCarga(cargar)
  const [elegidoId, setElegidoId] = useState<number>()
  const [edicion, setEdicion] = useState<Edicion>()
  const [vista, setVista] = useState<Vista>()
  const [informe, setInforme] = useState<DatosInforme>()
  const elegido = lotes?.find(({ id }) => id === elegidoId)

  // Estable entre dibujos: si cambiara, el mapa reiniciaría el trazo en curso.
  const alDibujar = useCallback((geometria: Poligono) => setEdicion((actual) => actual && { ...actual, geometria }), [])

  function guardado(lote: Lote) {
    const otros = (lotes ?? []).filter((l) => l.id !== lote.id)
    setDatos([...otros, lote].sort((a, b) => a.nombre.localeCompare(b.nombre, 'es')))
    setElegidoId(lote.id)
    setEdicion(undefined)
  }

  function borrado(id: number) {
    setDatos(lotes?.filter((lote) => lote.id !== id))
    setElegidoId(undefined)
  }

  return (
    <>
      {/* El informe se muestra encima: al volver, siguen el lote, la fecha y el mapa como estaban. */}
      <div className="lotes" inert={informe !== undefined}>
        <section className="panel" aria-label="Lotes">
          {edicion ? (
            <FormularioLote
              establecimientoId={establecimientoId}
              edicion={edicion}
              alRedibujar={() => setEdicion({ lote: edicion.lote, trazo: edicion.trazo + 1 })}
              alGuardar={guardado}
              alCancelar={() => setEdicion(undefined)}
            />
          ) : (
            <>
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
                      <span>{hectareas(lote.superficieHa)}</span>
                    </button>
                    {lote.id === elegidoId && (
                      <>
                        <AccionesLote
                          lote={lote}
                          alEditar={() => setEdicion({ lote, geometria: lote.geometria, trazo: 0 })}
                          alBorrar={() => borrado(lote.id)}
                        />
                        <Solicitudes loteId={lote.id} alMostrar={setVista} alInformar={setInforme} />
                      </>
                    )}
                  </li>
                ))}
              </ul>
              {lotes && <button onClick={() => setEdicion({ trazo: 0 })}>Dibujar un lote</button>}
            </>
          )}
        </section>
        <Mapa
          lotes={lotes ?? []}
          elegidoId={elegidoId}
          alElegir={setElegidoId}
          edicion={edicion}
          alDibujar={alDibujar}
          vista={vista}
        />
      </div>
      {informe && elegido && <Informe establecimiento={establecimiento} lote={elegido} datos={informe} alCerrar={() => setInforme(undefined)} />}
    </>
  )
}
