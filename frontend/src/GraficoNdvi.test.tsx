import { cleanup, fireEvent, render } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import { GraficoNdvi } from './GraficoNdvi'

afterEach(cleanup)

// Fechas a 0, 5 y 20 días: los puntos tienen que quedar separados según el tiempo, no parejos.
const PUNTOS = [
  { id: 1, fecha: '2026-01-01', ndviMedia: 0.2 },
  { id: 2, fecha: '2026-01-06', ndviMedia: 1.3 },
  { id: 3, fecha: '2026-01-21', ndviMedia: -0.1 },
]

const franja = (fecha: string) => document.querySelector(`[data-fecha="${fecha}"]`)!
const numero = (elemento: Element, atributo: string) => Number(elemento.getAttribute(atributo))
const lectura = () => document.querySelector('figcaption span')?.textContent

test('ubica cada punto por su fecha y su NDVI, sin salirse del eje de 0 a 1', () => {
  render(<GraficoNdvi puntos={PUNTOS} elegidoId={3} alElegir={() => {}} />)

  const guias = [...document.querySelectorAll('.guia')].map((guia) => numero(guia, 'y1'))
  const [cero, , uno] = guias as [number, number, number]
  const puntos = [...document.querySelectorAll('.punto:not(.elegido)')]
  const [x1, x2, x3] = puntos.map((p) => numero(p, 'cx')) as [number, number, number]
  expect((x2 - x1) / (x3 - x1)).toBeCloseTo(0.25)
  const alturas = puntos.map((p) => (cero - numero(p, 'cy')) / (cero - uno))
  expect(alturas[0]).toBeCloseTo(0.2)
  expect(alturas.slice(1)).toEqual([1, 0])
  expect(document.querySelector('.serie')?.getAttribute('points')).toBe(puntos.map((p) => `${p.getAttribute('cx')},${p.getAttribute('cy')}`).join(' '))
})

test('lee la fecha elegida, y al pasar el mouse la señalada', () => {
  render(<GraficoNdvi puntos={PUNTOS} elegidoId={1} alElegir={() => {}} />)
  expect(lectura()).toBe('01/01/2026: 0,20')

  fireEvent.mouseEnter(franja('2026-01-06'))
  expect(lectura()).toBe('06/01/2026: 1,30')

  fireEvent.mouseLeave(document.querySelector('svg')!)
  expect(lectura()).toBe('01/01/2026: 0,20')
})

test('las franjas cubren todo el ancho sin huecos, y tocar una elige su fecha', () => {
  const alElegir = vi.fn()
  render(<GraficoNdvi puntos={PUNTOS} elegidoId={1} alElegir={alElegir} />)

  const franjas = PUNTOS.map(({ fecha }) => franja(fecha))
  let fin = 0
  for (const f of franjas) {
    expect(numero(f, 'x')).toBeCloseTo(fin)
    fin = numero(f, 'x') + numero(f, 'width')
  }
  expect(fin).toBeCloseTo(300)

  fireEvent.click(franjas[1]!)
  expect(alElegir).toHaveBeenCalledExactlyOnceWith(2)
  expect(numero(document.querySelector('.elegido')!, 'cx')).toBe(numero(document.querySelector('.punto')!, 'cx'))
})
