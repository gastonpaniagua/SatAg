import { useCallback, useEffect, useState } from 'react'
import { mensajeDe } from './api'

/** Pide datos al mostrar el componente. 'cargar' no puede cambiar entre dibujos: definirla afuera o con useCallback. */
export function useCarga<T>(cargar: () => Promise<T>) {
  const [datos, setDatos] = useState<T>()
  const [error, setError] = useState('')
  const [intento, setIntento] = useState(0)

  useEffect(() => {
    // Si el componente ya no está, la respuesta que llegue tarde se ignora.
    let vigente = true
    setError('')
    cargar().then(
      (respuesta) => vigente && setDatos(respuesta),
      (e: unknown) => vigente && setError(mensajeDe(e)),
    )
    return () => {
      vigente = false
    }
  }, [cargar, intento])

  const reintentar = useCallback(() => setIntento((n) => n + 1), [])
  return { datos, setDatos, error, reintentar }
}
