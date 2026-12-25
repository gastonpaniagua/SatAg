import { polygon, type PathOptions, type Polygon } from 'leaflet'
import '@geoman-io/leaflet-geoman-free'
import '@geoman-io/leaflet-geoman-free/dist/leaflet-geoman.css'
import { useEffect } from 'react'
import { useMap } from 'react-leaflet'
import type { Poligono } from './api'
import { aLatLng, aPoligono } from './geometria'

interface Props {
  /** Polígono a corregir. Sin él, se dibuja uno desde cero. */
  inicial?: Poligono
  estilo: PathOptions
  alCambiar: (geometria: Poligono) => void
}

/** Dibuja un polígono en el mapa y después deja mover, agregar y quitar sus vértices. */
export function Dibujo({ inicial, estilo, alCambiar }: Props) {
  const mapa = useMap()

  useEffect(() => {
    let capa: Polygon | undefined

    function editar(nueva: Polygon) {
      capa = nueva
      // Los cruces se permiten acá: la API los rechaza y explica el motivo.
      capa.pm.enable({ allowSelfIntersection: true, removeLayerBelowMinVertexCount: false })
      capa.on('pm:edit', () => alCambiar(aPoligono(nueva)))
    }
    function terminar({ layer }: { layer: unknown }) {
      editar(layer as Polygon)
      alCambiar(aPoligono(layer as Polygon))
    }

    mapa.pm.setLang('es')
    mapa.on('pm:create', terminar)
    if (inicial) {
      editar(polygon(aLatLng(inicial), estilo).addTo(mapa))
    } else {
      mapa.pm.enableDraw('Polygon', { pathOptions: estilo, templineStyle: estilo, hintlineStyle: { ...estilo, dashArray: '5,5' } })
    }
    return () => {
      mapa.off('pm:create', terminar)
      mapa.pm.disableDraw()
      capa?.remove()
    }
  }, [mapa, inicial, estilo, alCambiar])

  return null
}
