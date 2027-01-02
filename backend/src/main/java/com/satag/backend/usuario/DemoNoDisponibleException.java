package com.satag.backend.usuario;

import org.springframework.http.HttpStatus;
import org.springframework.web.server.ResponseStatusException;

/** No se configuró DEMO_EMAIL, o esa cuenta no existe. */
class DemoNoDisponibleException extends ResponseStatusException {

	DemoNoDisponibleException() {
		super(HttpStatus.NOT_FOUND, "La demo no está disponible");
	}

}
