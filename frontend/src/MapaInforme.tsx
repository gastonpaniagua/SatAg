import { useState } from 'react'
import { urlDelMapa, type Poligono, type Resultado, type Zona } from './api'
import { ESTILO_ZONA } from './ndvi'

const METROS_POR_GRADO = 111_195
const ESCALA_M = 200

interface Props {
  titulo: string
  analisisId: number
  limites: Resultado['limitesMapa']
  contorno: Poligono
  zonas?: Zona[]
}

/** Mapa fijo del lote, en metros y con el norte arriba. No usa Leaflet ni fondos: se imprime siempre igual. */
export function MapaInforme({ titulo, analisisId, limites, contorno, zonas = [] }: Props) {
  const [fallo, setFallo] = useState(false)
  const { sur, oeste, norte, este } = limites

  // En la extensión de un lote alcanza con achicar los grados de longitud según la latitud.
  const metrosLongitud = METROS_POR_GRADO * Math.cos((((norte + sur) / 2) * Math.PI) / 180)
  const x = (longitud: number) => (longitud - oeste) * metrosLongitud
  const y = (latitud: number) => (norte - latitud) * METROS_POR_GRADO
  const trazo = ({ coordinates }: Poligono) =>
    coordinates.map((anillo) => `M${anillo.map(([lon, lat]) => `${x(lon).toFixed(1)} ${y(lat).toFixed(1)}`).join('L')}Z`).join('')

  const ancho = x(este)
  const alto = y(sur)
  const margen = Math.max(ancho, alto) * 0.04
  const letra = Math.max(ancho, alto) * 0.035
  const base = alto + margen * 2

  return (
    <figure className="mapa-informe">
      <figcaption>{titulo}</figcaption>
      {fallo && <p role="alert">No se pudo cargar el mapa de NDVI. Cerrá el informe y volvé a abrirlo.</p>}
      <svg
        viewBox={`${-margen} ${-margen} ${ancho + margen * 2} ${base + margen * 2}`}
        role="img"
        aria-label={titulo}
        fontSize={letra}
      >
        <image
          className="ndvi"
          href={urlDelMapa(analisisId)}
          width={ancho}
          height={alto}
          preserveAspectRatio="none"
          onError={() => setFallo(true)}
        />
        <path className="contorno" d={trazo(contorno)} />
        {zonas.map(({ properties: { numero, tipo }, geometry }) => (
          <g key={numero}>
            <path className="halo" d={trazo(geometry)} />
            <path className="borde-zona" d={trazo(geometry)} stroke={ESTILO_ZONA[tipo].color} strokeDasharray={ESTILO_ZONA[tipo].trazo} />
          </g>
        ))}
        {/* Los números van al final, para que ninguna zona los tape. */}
        {zonas.map(({ properties: { numero, tipo }, geometry }) => {
          const [longitud, latitud] = geometry.coordinates[0]![0]!
          return (
            <text key={numero} className="numero-zona" x={x(longitud)} y={y(latitud)} fill={ESTILO_ZONA[tipo].color}>
              {numero}
            </text>
          )
        })}
        <path className="regla" d={`M0 ${base - letra / 2}V${base}H${ESCALA_M}V${base - letra / 2}`} />
        <text x={ESCALA_M + letra / 2} y={base}>
          {ESCALA_M} m
        </text>
        <text x={ancho} y={base} textAnchor="end">
          Norte ↑
        </text>
      </svg>
    </figure>
  )
}
