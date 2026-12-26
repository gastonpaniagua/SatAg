import type { Resultado, Zona } from './api'
import { decimal, horaUtc, porcentaje } from './formato'
import { COLOR_SIN_DATO, describirZona, ESCALA_NDVI, ESTILO_ZONA } from './ndvi'

// Partes del resultado de una fecha que comparten el panel y el informe.

export function Escala() {
  return (
    <div>
      <strong>NDVI</strong>
      <div className="escala" style={{ background: `linear-gradient(to right, ${ESCALA_NDVI.join(', ')})` }} />
      <div className="escala-valores">
        <span>0 o menos</span>
        <span>0,5</span>
        <span>1</span>
      </div>
      <div className="sin-dato">
        <span style={{ background: COLOR_SIN_DATO }} />
        Sin dato (nubes o sombras)
      </div>
    </div>
  )
}

export function Estadisticas({ resultado }: { resultado: Resultado }) {
  return (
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
  )
}

export function ListaZonas({ zonas }: { zonas: Zona[] }) {
  if (zonas.length === 0) {
    return <p>No se encontraron.</p>
  }
  return (
    <ul aria-label="Zonas">
      {zonas.map(({ properties: zona }) => (
        <li key={zona.numero}>
          <span
            className="trazo"
            style={{ borderColor: ESTILO_ZONA[zona.tipo].color, borderTopStyle: ESTILO_ZONA[zona.tipo].trazo ? 'dashed' : 'solid' }}
          />
          {describirZona(zona)}
        </li>
      ))}
    </ul>
  )
}

export function AvisoNdvi() {
  return (
    <p className="aviso">
      El NDVI muestra diferencias en la vegetación; no diagnostica su causa (enfermedad, plaga, nutrientes, agua u otra).
    </p>
  )
}

/** Imágenes del lote que no tienen resultado, contadas por motivo. */
export interface Faltante {
  motivo: string
  cantidad: number
}

export function Faltantes({ faltantes }: { faltantes: Faltante[] }) {
  return faltantes.map(({ motivo, cantidad }) => (
    <small key={motivo}>
      {motivo}: {cantidad}
    </small>
  ))
}

/** Atribución que pide la licencia de Copernicus, con el año de cada imagen usada. */
export function atribucion(fechas: string[]): string {
  const anios = [...new Set(fechas.map((fecha) => fecha.slice(0, 4)))]
  return `Contiene datos modificados de Copernicus Sentinel ${anios.join(', ')}.`
}
