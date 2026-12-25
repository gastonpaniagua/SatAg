import { useState } from 'react'
import { decimal, fechaLegible } from './formato'

export interface Punto {
  id: number
  fecha: string
  ndviMedia: number
}

interface Props {
  /** En orden de fecha. */
  puntos: Punto[]
  elegidoId: number
  /** Si falta, el gráfico es fijo. */
  alElegir?: (id: number) => void
}

const ANCHO = 300
const ALTO = 150
/** Zona del trazo: deja lugar para los números a la izquierda y las fechas abajo. */
const CAJA = { izquierda: 28, derecha: 290, arriba: 10, abajo: 125 }

/** NDVI medio de cada imagen válida, con el eje fijo de 0 a 1 para que los lotes se puedan comparar. */
export function GraficoNdvi({ puntos, elegidoId, alElegir }: Props) {
  const [senaladoId, setSenaladoId] = useState<number>()

  // Una fecha sin hora se lee en UTC: la distancia entre puntos no depende del navegador.
  const inicio = Date.parse(puntos[0]!.fecha)
  const duracion = Date.parse(puntos.at(-1)!.fecha) - inicio
  const x = (fecha: string) => CAJA.izquierda + ((Date.parse(fecha) - inicio) / duracion) * (CAJA.derecha - CAJA.izquierda)
  const y = (ndvi: number) => CAJA.abajo - Math.min(1, Math.max(0, ndvi)) * (CAJA.abajo - CAJA.arriba)

  const marcas = puntos.map((punto) => ({ ...punto, x: x(punto.fecha), y: y(punto.ndviMedia) }))
  const elegida = marcas.find(({ id }) => id === elegidoId)!
  const leida = marcas.find(({ id }) => id === senaladoId) ?? elegida

  return (
    <figure className="grafico">
      <figcaption>
        <strong>NDVI medio</strong>
        <span>
          {fechaLegible(leida.fecha)}: {decimal(leida.ndviMedia)}
        </span>
      </figcaption>
      {/* Con el teclado, la fecha se elige en la lista que está debajo. */}
      <svg
        viewBox={`0 0 ${ANCHO} ${ALTO}`}
        role="img"
        aria-label={`NDVI medio de ${puntos.length} fechas, del ${fechaLegible(puntos[0]!.fecha)} al ${fechaLegible(puntos.at(-1)!.fecha)}`}
        onMouseLeave={() => setSenaladoId(undefined)}
      >
        {[0, 0.5, 1].map((valor) => (
          <g key={valor}>
            <line className="guia" x1={CAJA.izquierda} x2={CAJA.derecha} y1={y(valor)} y2={y(valor)} />
            <text x={CAJA.izquierda - 6} y={y(valor)} textAnchor="end" dominantBaseline="middle">
              {valor.toLocaleString('es-AR')}
            </text>
          </g>
        ))}
        <text x={CAJA.izquierda} y={ALTO - 6}>
          {fechaLegible(puntos[0]!.fecha)}
        </text>
        <text x={CAJA.derecha} y={ALTO - 6} textAnchor="end">
          {fechaLegible(puntos.at(-1)!.fecha)}
        </text>
        <line className="cursor" x1={leida.x} x2={leida.x} y1={CAJA.arriba} y2={CAJA.abajo} />
        <polyline className="serie" points={marcas.map((marca) => `${marca.x},${marca.y}`).join(' ')} />
        {marcas.map((marca) => (
          <circle key={marca.id} className="punto" cx={marca.x} cy={marca.y} r={3} />
        ))}
        <circle className="punto elegido" cx={elegida.x} cy={elegida.y} r={5.5} />
        {/* Cada fecha responde en toda la franja que tiene más cerca: los puntos solos son difíciles de acertar. */}
        {alElegir && marcas.map((marca, i) => {
          const desde = i === 0 ? 0 : (marcas[i - 1]!.x + marca.x) / 2
          const hasta = i === marcas.length - 1 ? ANCHO : (marca.x + marcas[i + 1]!.x) / 2
          return (
            <rect
              key={marca.id}
              className="franja"
              data-fecha={marca.fecha}
              x={desde}
              width={hasta - desde}
              height={ALTO}
              onMouseEnter={() => setSenaladoId(marca.id)}
              onClick={() => alElegir(marca.id)}
            />
          )
        })}
      </svg>
    </figure>
  )
}
