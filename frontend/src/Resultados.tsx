import { useCallback, useEffect, useState } from 'react'
import { listarAnalisis, listarZonas, type Analisis, type Resultado, type Zona, type Zonas } from './api'
import { EstadoCarga } from './EstadoCarga'
import { fechaLegible } from './formato'
import { GraficoNdvi } from './GraficoNdvi'
import type { DatosInforme, Hecho } from './Informe'
import { atribucion, AvisoNdvi, Escala, Estadisticas, Faltantes, ListaZonas } from './PartesResultado'
import { useCarga } from './useCarga'

/** Lo que se dibuja en el mapa. Las zonas llegan después que el resto. */
export interface Vista {
  analisisId: number
  fecha: string
  limites: Resultado['limitesMapa']
  zonas?: Zonas
}

interface Props {
  loteId: number
  /** Cuando cambia hay imágenes nuevas, y se vuelve a pedir la lista. */
  version: number
  alMostrar: (vista?: Vista) => void
  alInformar: (datos: DatosInforme) => void
}

/** Elige una fecha analizada y muestra su resultado. Empieza por la más reciente. */
export function Resultados({ loteId, version, alMostrar, alInformar }: Props) {
  const cargar = useCallback(() => listarAnalisis(loteId), [loteId, version])
  const { datos: analisis, error, reintentar } = useCarga(cargar)
  const [elegidoId, setElegidoId] = useState<number>()

  if (!analisis) {
    return <EstadoCarga error={error} reintentar={reintentar} />
  }
  const hechos = analisis.flatMap(({ id, fecha, resultado }) => (resultado ? [{ id, fecha, resultado }] : []))
  const contar = (...estados: Analisis['estado'][]) => analisis.filter(({ estado }) => estados.includes(estado)).length
  const faltantes = [
    { motivo: 'Imágenes descartadas por nubes', cantidad: contar('sin_datos') },
    { motivo: 'Imágenes que no se pudieron analizar', cantidad: contar('error') },
    { motivo: 'Imágenes todavía en análisis', cantidad: contar('pendiente', 'en_proceso') },
  ].filter(({ cantidad }) => cantidad > 0)
  const elegido = hechos.find(({ id }) => id === elegidoId) ?? hechos.at(-1)

  return (
    <div className="resultados">
      {error && <EstadoCarga error={error} reintentar={reintentar} />}
      {elegido && (
        <>
          {hechos.length > 1 && (
            <GraficoNdvi
              puntos={hechos.map(({ id, fecha, resultado }) => ({ id, fecha, ndviMedia: resultado.ndviMedia }))}
              elegidoId={elegido.id}
              alElegir={setElegidoId}
            />
          )}
          <label className="campo">
            Fecha de la imagen
            <select value={elegido.id} onChange={(evento) => setElegidoId(Number(evento.target.value))}>
              {hechos.map(({ id, fecha }) => (
                <option key={id} value={id}>
                  {fechaLegible(fecha)}
                </option>
              ))}
            </select>
          </label>
          <Detalle
            key={elegido.id}
            hecho={elegido}
            alMostrar={alMostrar}
            alInformar={(zonas) => alInformar({ elegido, zonas, hechos, faltantes })}
          />
        </>
      )}
      <Faltantes faltantes={faltantes} />
    </div>
  )
}

interface PropsDetalle {
  hecho: Hecho
  alMostrar: (vista?: Vista) => void
  alInformar: (zonas: Zona[]) => void
}

function Detalle({ hecho: { id: analisisId, fecha, resultado }, alMostrar, alInformar }: PropsDetalle) {
  const cargar = useCallback(() => listarZonas(analisisId), [analisisId])
  const { datos: zonas, error, reintentar } = useCarga(cargar)

  useEffect(() => {
    alMostrar({ analisisId, fecha, limites: resultado.limitesMapa, zonas })
    return () => alMostrar(undefined)
  }, [alMostrar, analisisId, fecha, resultado, zonas])

  return (
    <>
      <Escala />
      <Estadisticas resultado={resultado} />
      <div>
        <strong>Zonas distintas al resto del lote</strong>
        {zonas ? <ListaZonas zonas={zonas.features} /> : <EstadoCarga error={error} reintentar={reintentar} />}
      </div>
      <AvisoNdvi />
      <small>
        {atribucion([fecha])} Imagen {resultado.imagenId}
      </small>
      {zonas && (
        <button className="secundario" onClick={() => alInformar(zonas.features)}>
          Ver informe
        </button>
      )}
    </>
  )
}
