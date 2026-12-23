package com.satag.backend.comun;

import java.util.Map;
import java.util.stream.Collectors;

import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.HttpStatusCode;
import org.springframework.http.ProblemDetail;
import org.springframework.http.ResponseEntity;
import org.springframework.security.authentication.BadCredentialsException;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;
import org.springframework.web.context.request.WebRequest;
import org.springframework.web.servlet.mvc.method.annotation.ResponseEntityExceptionHandler;

@RestControllerAdvice
class ErroresApi extends ResponseEntityExceptionHandler {

	/** Mismo mensaje si falla el email o la contraseña: no revela qué cuentas existen. */
	@ExceptionHandler
	ProblemDetail credencialesIncorrectas(BadCredentialsException error) {
		return ProblemDetail.forStatusAndDetail(HttpStatus.UNAUTHORIZED, "Email o contraseña incorrectos");
	}

	/** Agrega qué campo falló y por qué, para que el formulario lo muestre. */
	@Override
	protected ResponseEntity<Object> handleMethodArgumentNotValid(MethodArgumentNotValidException error,
			HttpHeaders headers, HttpStatusCode status, WebRequest request) {
		ProblemDetail cuerpo = ProblemDetail.forStatusAndDetail(status, "Hay datos inválidos");
		Map<String, String> errores = error.getBindingResult().getFieldErrors().stream().collect(
				Collectors.toMap(e -> e.getField(), e -> e.getDefaultMessage(), (primero, otro) -> primero));
		cuerpo.setProperty("errores", errores);
		return handleExceptionInternal(error, cuerpo, headers, status, request);
	}

}
