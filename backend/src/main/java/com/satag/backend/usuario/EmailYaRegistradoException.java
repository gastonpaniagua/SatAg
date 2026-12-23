package com.satag.backend.usuario;

import org.springframework.http.HttpStatus;
import org.springframework.web.server.ResponseStatusException;

class EmailYaRegistradoException extends ResponseStatusException {

	EmailYaRegistradoException() {
		super(HttpStatus.CONFLICT, "Ya existe una cuenta con ese email");
	}

}
