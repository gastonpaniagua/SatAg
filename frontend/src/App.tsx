import { useCallback, useEffect, useState } from 'react'
import { mensajeDe, salir, usuarioActual, type Usuario } from './api'
import { Acceso } from './Acceso'

export function App() {
  // undefined: todavía no se sabe si hay una sesión abierta.
  const [usuario, setUsuario] = useState<Usuario | null>()
  const [error, setError] = useState('')

  const actualizar = useCallback(async (pedido: () => Promise<Usuario | null>) => {
    setError('')
    try {
      setUsuario(await pedido())
    } catch (e) {
      setError(mensajeDe(e))
    }
  }, [])

  useEffect(() => {
    void actualizar(usuarioActual)
  }, [actualizar])

  if (usuario === undefined) {
    return (
      <main className="centrado">
        {error ? (
          <>
            <p role="alert">{error}</p>
            <button onClick={() => actualizar(usuarioActual)}>Reintentar</button>
          </>
        ) : (
          <p role="status">Cargando…</p>
        )}
      </main>
    )
  }
  if (usuario === null) {
    return <Acceso alEntrar={setUsuario} />
  }
  return (
    <>
      <header className="barra">
        <strong>SatAg</strong>
        <span>{usuario.nombre}</span>
        <button className="secundario" onClick={() => actualizar(salir)}>
          Salir
        </button>
      </header>
      <main>
        {error && <p role="alert">{error}</p>}
        <h1>Hola, {usuario.nombre}</h1>
        <p>Acá vas a ver tus lotes en el mapa.</p>
      </main>
    </>
  )
}
