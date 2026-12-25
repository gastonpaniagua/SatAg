package com.satag.backend.usuario;

import java.time.Duration;

import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.web.server.ResponseStatusException;

public class DemasiadosIntentosException extends ResponseStatusException {

	private final long segundos;

	DemasiadosIntentosException(Duration espera) {
		super(HttpStatus.TOO_MANY_REQUESTS, mensaje(haciaArriba(espera.toMillis(), 60_000)));
		this.segundos = haciaArriba(espera.toMillis(), 1000);
	}

	@Override
	public HttpHeaders getHeaders() {
		var encabezados = new HttpHeaders();
		encabezados.set(HttpHeaders.RETRY_AFTER, String.valueOf(segundos));
		return encabezados;
	}

	private static String mensaje(long minutos) {
		return "Demasiados intentos. Probá de nuevo en " + minutos + (minutos == 1 ? " minuto." : " minutos.");
	}

	private static long haciaArriba(long milisegundos, long unidad) {
		return Math.ceilDiv(milisegundos, unidad);
	}

}
