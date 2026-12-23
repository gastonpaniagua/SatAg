package com.satag.backend.comun;

import org.hibernate.exception.ConstraintViolationException;
import org.springframework.dao.DataIntegrityViolationException;

/** Reconoce qué restricción de la base rechazó una operación, por el nombre que tiene en las migraciones. */
public final class Restricciones {

	private Restricciones() {
	}

	public static boolean fallo(DataIntegrityViolationException error, String restriccion) {
		return error.getCause() instanceof ConstraintViolationException causa
				&& restriccion.equals(causa.getConstraintName());
	}

}
