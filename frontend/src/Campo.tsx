import { useId, type InputHTMLAttributes } from 'react'

interface Props extends InputHTMLAttributes<HTMLInputElement> {
  nombre: string
  etiqueta: string
  error?: string
}

/** Campo de formulario con su etiqueta y su error, unidos para los lectores de pantalla. */
export function Campo({ nombre, etiqueta, error, ...resto }: Props) {
  const id = useId()
  return (
    <div className="campo">
      <label htmlFor={id}>{etiqueta}</label>
      <input {...resto} id={id} name={nombre} aria-invalid={!!error} aria-describedby={error ? `${id}-error` : undefined} />
      {error && (
        <small id={`${id}-error`} className="error">
          {error}
        </small>
      )}
    </div>
  )
}
