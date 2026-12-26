import { useState, type FormEvent } from 'react'
import { ErrorApi, entrar, mensajeDe, registrarse, type Usuario } from './api'
import { Campo } from './Campo'

/** Pantalla para entrar o crear una cuenta. */
export function Acceso({ alEntrar, aviso }: { alEntrar: (usuario: Usuario | null) => void; aviso: string }) {
  const [esRegistro, setEsRegistro] = useState(false)
  const [errores, setErrores] = useState<Record<string, string>>({})
  const [mensaje, setMensaje] = useState(aviso)
  const [enviando, setEnviando] = useState(false)

  async function enviar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    const datos = new FormData(evento.currentTarget)
    const valor = (campo: string) => String(datos.get(campo) ?? '')
    setErrores({})
    setMensaje('')
    setEnviando(true)
    try {
      alEntrar(
        esRegistro
          ? await registrarse(valor('nombre'), valor('email'), valor('password'))
          : await entrar(valor('email'), valor('password')),
      )
    } catch (error) {
      setErrores(error instanceof ErrorApi ? error.errores : {})
      setMensaje(mensajeDe(error))
    } finally {
      setEnviando(false)
    }
  }

  function cambiar() {
    setEsRegistro(!esRegistro)
    setErrores({})
    setMensaje('')
  }

  return (
    <main className="centrado">
      <h1>SatAg</h1>
      <p>Seguimiento de lotes con imágenes satelitales</p>
      {/* noValidate: los mensajes los da la API, que es la que decide. */}
      <form className="tarjeta" onSubmit={enviar} noValidate>
        <h2>{esRegistro ? 'Crear cuenta' : 'Entrar'}</h2>
        {mensaje && <p role="alert">{mensaje}</p>}
        {esRegistro && <Campo nombre="nombre" etiqueta="Nombre" autoComplete="name" error={errores.nombre} />}
        <Campo nombre="email" etiqueta="Email" type="email" autoComplete="email" error={errores.email} />
        <Campo
          nombre="password"
          etiqueta="Contraseña"
          type="password"
          autoComplete={esRegistro ? 'new-password' : 'current-password'}
          error={errores.password}
        />
        <button disabled={enviando}>{enviando ? 'Un momento…' : esRegistro ? 'Crear cuenta' : 'Entrar'}</button>
      </form>
      <button className="enlace" onClick={cambiar} disabled={enviando}>
        {esRegistro ? 'Ya tengo cuenta' : 'Crear una cuenta nueva'}
      </button>
    </main>
  )
}
