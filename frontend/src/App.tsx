import { useCallback, useEffect, useState } from 'react'
import { alVencerSesion, mensajeDe, salir, usuarioAlAbrir, type Usuario } from './api'
import { Acceso } from './Acceso'
import { Establecimientos } from './Establecimientos'

const AVISAR_DEMORA_MS = 4000

/** Si la espera se alarga, explica por qué: en el hosting gratuito la API se apaga cuando nadie la usa. */
function Cargando() {
  const [demorado, setDemorado] = useState(false)

  useEffect(() => {
    const espera = setTimeout(() => setDemorado(true), AVISAR_DEMORA_MS)
    return () => clearTimeout(espera)
  }, [])

  return (
    <p role="status">
      {demorado ? 'El servidor está arrancando. Puede tardar unos minutos: la página sigue sola.' : 'Cargando…'}
    </p>
  )
}

export function App() {
  // undefined: todavía no se sabe si hay una sesión abierta.
  const [usuario, setUsuario] = useState<Usuario | null>()
  const [error, setError] = useState('')
  const [vencida, setVencida] = useState(false)

  const actualizar = useCallback(async (pedido: () => Promise<Usuario | null>) => {
    setError('')
    setVencida(false)
    try {
      setUsuario(await pedido())
    } catch (e) {
      setError(mensajeDe(e))
    }
  }, [])

  useEffect(() => {
    void actualizar(usuarioAlAbrir)
    alVencerSesion(() => {
      setUsuario(null)
      setVencida(true)
    })
  }, [actualizar])

  if (usuario === undefined) {
    return (
      <main className="centrado">
        {error ? (
          <>
            <p role="alert">{error}</p>
            <button onClick={() => actualizar(usuarioAlAbrir)}>Reintentar</button>
          </>
        ) : (
          <Cargando />
        )}
      </main>
    )
  }
  if (usuario === null) {
    return <Acceso alEntrar={setUsuario} aviso={vencida ? 'Tu sesión venció. Volvé a entrar.' : ''} />
  }
  return (
    <div className="pantalla">
      <header className="barra">
        <strong>SatAg</strong>
        <span>{usuario.nombre}</span>
        <button className="secundario" onClick={() => actualizar(salir)}>
          Salir
        </button>
      </header>
      <main>
        {error && <p role="alert">{error}</p>}
        <Establecimientos />
      </main>
    </div>
  )
}
