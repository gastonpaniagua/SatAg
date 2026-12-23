package com.satag.backend.comun;

import org.springframework.dao.DataIntegrityViolationException;

/** Reconoce qué restricción de la base rechazó una operación, por el nombre que tiene en las migraciones. */
public final class Restricciones {

	private Restricciones() {
	}

	/** PostgreSQL nombra la restricción entre comillas en el mensaje, se use JPA o SQL directo. */
	public static boolean fallo(DataIntegrityViolationException error, String restriccion) {
		return String.valueOf(error.getMostSpecificCause().getMessage()).contains('"' + restriccion + '"');
	}

}
