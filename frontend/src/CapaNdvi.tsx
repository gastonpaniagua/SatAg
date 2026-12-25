import type { Feature } from 'geojson'
import type { Layer } from 'leaflet'
import { GeoJSON, ImageOverlay } from 'react-leaflet'
import { urlDelMapa, type Zona } from './api'
import { fechaLegible } from './formato'
import { describirZona, ESTILO_ZONA } from './ndvi'
import type { Vista } from './Resultados'

/** Capa de Leaflet donde va la imagen: el mapa la crea debajo de los contornos. */
export const PANEL_NDVI = 'ndvi'

/** El NDVI de una fecha y sus zonas, sobre el mapa. */
export function CapaNdvi({ vista }: { vista: Vista }) {
  const { sur, oeste, norte, este } = vista.limites
  return (
    <>
      <ImageOverlay
        className="ndvi"
        pane={PANEL_NDVI}
        url={urlDelMapa(vista.analisisId)}
        bounds={[
          [sur, oeste],
          [norte, este],
        ]}
        alt={`NDVI del ${fechaLegible(vista.fecha)}`}
      />
      {vista.zonas && <GeoJSON data={vista.zonas} style={estilo} onEachFeature={rotular} />}
    </>
  )
}

function estilo(zona?: Feature) {
  const { color, trazo } = ESTILO_ZONA[(zona as Zona).properties.tipo]
  return { className: 'zona', color, dashArray: trazo, weight: 3, fillOpacity: 0 }
}

function rotular(zona: Feature, capa: Layer) {
  capa.bindTooltip(describirZona((zona as Zona).properties), { sticky: true })
}
