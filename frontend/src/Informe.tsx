import { useEffect } from 'react'
import type { Establecimiento, Lote, Resultado, Zona } from './api'
import { decimal, fechaLegible, hectareas, porcentaje } from './formato'
import { GraficoNdvi } from './GraficoNdvi'
import { MapaInforme } from './MapaInforme'
import { atribucion, AvisoNdvi, Escala, Estadisticas, Faltantes, ListaZonas, type Faltante } from './PartesResultado'

/** Una imagen que se pudo analizar. */
export interface Hecho {
  id: number
  fecha: string
  resultado: Resultado
}

/** Lo que se veía en el panel al pedir el informe. */
export interface DatosInforme {
  elegido: Hecho
  zonas: Zona[]
  /** Todas las imágenes válidas del lote, en orden de fecha. */
  hechos: Hecho[]
  faltantes: Faltante[]
}

interface Props {
  establecimiento: Establecimiento
  lote: Lote
  datos: DatosInforme
  alCerrar: () => void
}

/** Informe de una fecha del lote, para imprimir o guardar como PDF desde el navegador. */
export function Informe({ establecimiento, lote, datos, alCerrar }: Props) {
  const { elegido, zonas, hechos, faltantes } = datos
  const mapa = { analisisId: elegido.id, limites: elegido.resultado.limitesMapa, contorno: lote.geometria }

  // El navegador propone el título de la página como nombre del PDF.
  useEffect(() => {
    const anterior = document.title
    document.title = `Informe ${lote.nombre} ${elegido.fecha}`
    return () => {
      document.title = anterior
    }
  }, [lote.nombre, elegido.fecha])

  return (
    <article className="informe" aria-label="Informe del lote">
      <div className="informe-acciones">
        <button className="secundario" onClick={alCerrar} autoFocus>
          Volver al mapa
        </button>
        <button onClick={() => window.print()}>Imprimir o guardar como PDF</button>
      </div>

      <header>
        <h1>Informe: {lote.nombre}</h1>
        <p>
          {establecimiento.nombre}
          {establecimiento.localidad && ` (${establecimiento.localidad})`} · {hectareas(lote.superficieHa)} · Imagen Sentinel-2 del{' '}
          {fechaLegible(elegido.fecha)}
        </p>
      </header>

      <section>
        <h2>NDVI del {fechaLegible(elegido.fecha)}</h2>
        <div className="informe-columnas">
          <MapaInforme titulo="NDVI" {...mapa} />
          <MapaInforme titulo="Zonas distintas al resto del lote" {...mapa} zonas={zonas} />
        </div>
        <div className="informe-columnas">
          <div>
            <Escala />
            <Estadisticas resultado={elegido.resultado} />
          </div>
          <div>
            <strong>Zonas distintas al resto del lote</strong>
            <ListaZonas zonas={zonas} />
            <small>Son sectores de 0,20 ha o más cuyo NDVI se aparta más de 0,10 de la mediana del lote.</small>
          </div>
        </div>
        <AvisoNdvi />
      </section>

      <section>
        <h2>Evolución</h2>
        {hechos.length > 1 && (
          <GraficoNdvi puntos={hechos.map(({ id, fecha, resultado }) => ({ id, fecha, ndviMedia: resultado.ndviMedia }))} elegidoId={elegido.id} />
        )}
        <table>
          <thead>
            <tr>
              <th>Fecha</th>
              <th>NDVI medio</th>
              <th>Sin nubes</th>
              <th>ID de la imagen</th>
            </tr>
          </thead>
          <tbody>
            {hechos.map(({ id, fecha, resultado }) => (
              <tr key={id}>
                <td>{fechaLegible(fecha)}</td>
                <td>{decimal(resultado.ndviMedia)}</td>
                <td>{porcentaje(resultado.porcentajeValido)}</td>
                <td>{resultado.imagenId}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <Faltantes faltantes={faltantes} />
      </section>

      <footer>
        <small>
          {atribucion(hechos.map(({ fecha }) => fecha))} Procesado con Google Earth Engine. Las fechas y horas están en UTC.
        </small>
      </footer>
    </article>
  )
}
