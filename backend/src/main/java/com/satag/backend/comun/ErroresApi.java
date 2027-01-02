package com.satag.backend.comun;

import java.util.Map;
import java.util.stream.Collectors;

import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.HttpStatusCode;
import org.springframework.http.ProblemDetail;
import org.springframework.http.ResponseEntity;
import org.springframework.security.authentication.BadCredentialsException;
import org.springframework.security.authentication.InternalAuthenticationServiceException;
import org.springframework.security.authorization.AuthorizationDeniedException;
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

	/** Por ejemplo, si no responde la base. Sin esto, Spring Security terminaría el pedido con un 200 vacío. */
	@ExceptionHandler
	ProblemDetail falloAlIniciarSesion(InternalAuthenticationServiceException error) {
		return ProblemDetail.forStatusAndDetail(HttpStatus.INTERNAL_SERVER_ERROR,
				"No se pudo iniciar sesión. Probá de nuevo en un rato.");
	}

	/** La única cuenta con permisos recortados es la de la demo. */
	@ExceptionHandler
	ProblemDetail soloLectura(AuthorizationDeniedException error) {
		return ProblemDetail.forStatusAndDetail(HttpStatus.FORBIDDEN,
				"La demo es de solo lectura. Creá tu cuenta para cargar tus lotes.");
	}

	/** Agrega qué campo falló y por qué, para que el formulario lo muestre. */
	@Override
	protected ResponseEntity<Object> handleMethodArgumentNotValid(MethodArgumentNotValidException error,
			HttpHeaders headers, HttpStatusCode status, WebRequest request) {
		Map<String, String> errores = error.getBindingResult().getFieldErrors().stream().collect(
				Collectors.toMap(e -> e.getField(), e -> e.getDefaultMessage(), (primero, otro) -> primero));
		return handleExceptionInternal(error, datosInvalidos(errores), headers, status, request);
	}

	@ExceptionHandler
	ProblemDetail datoInvalido(DatoInvalidoException error) {
		return datosInvalidos(Map.of(error.getCampo(), error.getMessage()));
	}

	private static ProblemDetail datosInvalidos(Map<String, String> errores) {
		ProblemDetail cuerpo = ProblemDetail.forStatusAndDetail(HttpStatus.BAD_REQUEST, "Hay datos inválidos");
		cuerpo.setProperty("errores", errores);
		return cuerpo;
	}

}
