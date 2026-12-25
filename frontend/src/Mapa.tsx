import { latLngBounds, type LatLngBoundsExpression, type LatLngTuple } from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { useEffect, useMemo } from 'react'
import { LayersControl, MapContainer, Polygon, TileLayer, Tooltip, useMap } from 'react-leaflet'
import type { Lote, Poligono } from './api'
import { Dibujo } from './Dibujo'
import type { Edicion } from './FormularioLote'
import { aLatLng } from './geometria'

/** Provincia de Córdoba: lo que se ve cuando todavía no hay lotes. */
const CORDOBA: LatLngBoundsExpression = [
  [-35, -65.8],
  [-29.5, -61.8],
]

// Colores que se distinguen sobre los dos fondos.
const NORMAL = { color: '#22b8f0', weight: 3, fillOpacity: 0.1 }
const ELEGIDO = { color: '#ff6b2c', weight: 4, fillOpacity: 0.1 }

interface Props {
  lotes: Lote[]
  elegidoId?: number
  alElegir: (id: number) => void
  /** El lote que se está dibujando o editando. Mientras tanto no se eligen otros. */
  edicion?: Edicion
  alDibujar: (geometria: Poligono) => void
}

export function Mapa({ lotes, elegidoId, alElegir, edicion, alDibujar }: Props) {
  const contornos = useMemo(() => lotes.map((lote) => ({ lote, puntos: aLatLng(lote.geometria) })), [lotes])
  const visibles = contornos.filter(({ lote }) => elegidoId === undefined || lote.id === elegidoId)

  return (
    <MapContainer className="mapa" bounds={CORDOBA}>
      <LayersControl>
        <LayersControl.BaseLayer name="Satélite" checked>
          {/* Uso no comercial (CC BY-NC-SA 4.0). Sentinel-2 tiene píxeles de 10 m: más zoom que 14 no suma detalle. */}
          <TileLayer
            url="https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless-2025_3857/default/g/{z}/{y}/{x}.jpg"
            maxNativeZoom={14}
            maxZoom={19}
            attribution='<a href="https://cloudless.eox.at">EOxCloudless</a> by <a href="https://eox.at">EOX IT Services GmbH</a> (Contains modified Copernicus Sentinel data 2025)'
          />
        </LayersControl.BaseLayer>
        <LayersControl.BaseLayer name="Mapa">
          <TileLayer
            url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
            maxZoom={19}
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          />
        </LayersControl.BaseLayer>
      </LayersControl>
      {contornos
        .filter(({ lote }) => lote.id !== edicion?.lote?.id)
        .map(({ lote, puntos }) => (
          <Polygon
            key={lote.id}
            positions={puntos}
            pathOptions={lote.id === elegidoId ? ELEGIDO : NORMAL}
            eventHandlers={{ click: () => !edicion && alElegir(lote.id) }}
          >
            <Tooltip>{lote.nombre}</Tooltip>
          </Polygon>
        ))}
      {edicion && (
        <Dibujo
          key={edicion.trazo}
          inicial={edicion.trazo === 0 ? edicion.lote?.geometria : undefined}
          estilo={ELEGIDO}
          alCambiar={alDibujar}
        />
      )}
      <Encuadre puntos={visibles.flatMap(({ puntos }) => puntos.flat())} />
    </MapContainer>
  )
}

/** Centra el mapa en los puntos cada vez que cambian. */
function Encuadre({ puntos }: { puntos: LatLngTuple[] }) {
  const mapa = useMap()
  // Se compara el contenido: el arreglo es nuevo en cada dibujo, y recentrar siempre pelearía con el usuario.
  const clave = JSON.stringify(puntos)
  useEffect(() => {
    const nuevos = JSON.parse(clave) as LatLngTuple[]
    if (nuevos.length > 0) {
      // Sin animación: Leaflet falla si el mapa se cierra a mitad de una.
      mapa.fitBounds(latLngBounds(nuevos), { padding: [30, 30], maxZoom: 17, animate: false })
    }
  }, [mapa, clave])
  return null
}
