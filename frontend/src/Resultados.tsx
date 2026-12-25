import { useCallback, useEffect, useState } from 'react'
import { listarAnalisis, listarZonas, type Resultado, type Zonas } from './api'
import { EstadoCarga } from './EstadoCarga'
import { decimal, fechaLegible, horaUtc, porcentaje } from './formato'
import { GraficoNdvi } from './GraficoNdvi'
import { describirZona, ESCALA_NDVI, ESTILO_ZONA } from './ndvi'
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
}

/** Elige una fecha analizada y muestra su resultado. Empieza por la más reciente. */
export function Resultados({ loteId, version, alMostrar }: Props) {
  const cargar = useCallback(() => listarAnalisis(loteId), [loteId, version])
  const { datos: analisis, error, reintentar } = useCarga(cargar)
  const [elegidoId, setElegidoId] = useState<number>()

  if (!analisis) {
    return <EstadoCarga error={error} reintentar={reintentar} />
  }
  const hechos = analisis.flatMap(({ id, fecha, resultado }) => (resultado ? [{ id, fecha, resultado }] : []))
  const descartadas = analisis.filter(({ estado }) => estado === 'sin_datos').length
  const fallidas = analisis.filter(({ estado }) => estado === 'error').length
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
          <Detalle key={elegido.id} analisisId={elegido.id} fecha={elegido.fecha} resultado={elegido.resultado} alMostrar={alMostrar} />
        </>
      )}
      {descartadas > 0 && <small>Imágenes descartadas por nubes: {descartadas}</small>}
      {fallidas > 0 && <small>Imágenes que no se pudieron analizar: {fallidas}</small>}
    </div>
  )
}

interface PropsDetalle {
  analisisId: number
  fecha: string
  resultado: Resultado
  alMostrar: (vista?: Vista) => void
}

function Detalle({ analisisId, fecha, resultado, alMostrar }: PropsDetalle) {
  const cargar = useCallback(() => listarZonas(analisisId), [analisisId])
  const { datos: zonas, error, reintentar } = useCarga(cargar)

  useEffect(() => {
    alMostrar({ analisisId, fecha, limites: resultado.limitesMapa, zonas })
    return () => alMostrar(undefined)
  }, [alMostrar, analisisId, fecha, resultado, zonas])

  return (
    <>
      <div>
        <strong>NDVI</strong>
        <div className="escala" style={{ background: `linear-gradient(to right, ${ESCALA_NDVI.join(', ')})` }} />
        <div className="escala-valores">
          <span>0 o menos</span>
          <span>0,5</span>
          <span>1</span>
        </div>
      </div>
      <dl>
        <dt>Media</dt>
        <dd>{decimal(resultado.ndviMedia)}</dd>
        <dt>Mediana</dt>
        <dd>{decimal(resultado.ndviP50)}</dd>
        <dt>Desvío estándar</dt>
        <dd>{decimal(resultado.ndviDesvio)}</dd>
        <dt>Percentiles 10 y 90</dt>
        <dd>
          {decimal(resultado.ndviP10)} y {decimal(resultado.ndviP90)}
        </dd>
        <dt>Superficie sin nubes</dt>
        <dd>{porcentaje(resultado.porcentajeValido)}</dd>
        <dt>Hora de la imagen</dt>
        <dd>{horaUtc(resultado.adquiridaEn)} UTC</dd>
      </dl>
      <div>
        <strong>Zonas distintas al resto del lote</strong>
        {!zonas && <EstadoCarga error={error} reintentar={reintentar} />}
        {zonas?.features.length === 0 && <p>No se encontraron.</p>}
        {zonas && zonas.features.length > 0 && (
          <ul aria-label="Zonas">
            {zonas.features.map(({ properties: zona }) => (
              <li key={zona.numero}>
                <span
                  className="trazo"
                  style={{ borderColor: ESTILO_ZONA[zona.tipo].color, borderTopStyle: ESTILO_ZONA[zona.tipo].trazo ? 'dashed' : 'solid' }}
                />
                {describirZona(zona)}
              </li>
            ))}
          </ul>
        )}
      </div>
      <p className="aviso">
        El NDVI muestra diferencias en la vegetación; no diagnostica su causa (enfermedad, plaga, nutrientes, agua u otra).
      </p>
      <small>
        Contiene datos modificados de Copernicus Sentinel {fecha.slice(0, 4)}. Imagen {resultado.imagenId}
      </small>
    </>
  )
}
