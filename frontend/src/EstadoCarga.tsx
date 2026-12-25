/** Lo que se ve mientras los datos no llegaron: el aviso de carga, o el error con su reintento. */
export function EstadoCarga({ error, reintentar }: { error: string; reintentar: () => void }) {
  if (!error) {
    return <p role="status">Cargando…</p>
  }
  return (
    <>
      <p role="alert">{error}</p>
      <button onClick={reintentar}>Reintentar</button>
    </>
  )
}
