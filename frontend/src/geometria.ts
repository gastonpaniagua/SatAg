import type { LatLngTuple, Polygon } from 'leaflet'
import type { Poligono } from './api'

/** GeoJSON usa [longitud, latitud]; Leaflet, [latitud, longitud]. */
export function aLatLng(poligono: Poligono): LatLngTuple[][] {
  return poligono.coordinates.map((anillo) => anillo.map(([lon, lat]) => [lat, lon]))
}

/** Lo dibujado en el mapa, con el anillo cerrado y 6 decimales (unos 10 cm). */
export function aPoligono(capa: Polygon): Poligono {
  return capa.toGeoJSON(6).geometry as Poligono
}
