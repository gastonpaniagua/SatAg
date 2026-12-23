package com.satag.backend.comun;

/** Un campo del pedido no cumple una regla que las anotaciones de validación no pueden expresar. */
public class DatoInvalidoException extends RuntimeException {

	private final String campo;

	public DatoInvalidoException(String campo, String mensaje) {
		super(mensaje);
		this.campo = campo;
	}

	String getCampo() {
		return campo;
	}

}
