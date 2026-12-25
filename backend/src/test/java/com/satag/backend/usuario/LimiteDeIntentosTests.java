package com.satag.backend.usuario;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatCode;
import static org.assertj.core.api.Assertions.assertThatExceptionOfType;

import java.time.Clock;
import java.time.Duration;
import java.time.Instant;
import java.time.ZoneId;
import java.time.ZoneOffset;
import java.util.Collections;
import java.util.concurrent.Callable;
import java.util.concurrent.Executors;

import org.junit.jupiter.api.Test;

/** El límite de intentos con un reloj manejado por el test: sin esperas reales. */
class LimiteDeIntentosTests {

	static final String IP = "203.0.113.1";

	static class RelojDePrueba extends Clock {

		Instant ahora = Instant.parse("2026-12-25T12:00:00Z");

		void avanzar(Duration tiempo) {
			ahora = ahora.plus(tiempo);
		}

		@Override
		public Instant instant() {
			return ahora;
		}

		@Override
		public ZoneId getZone() {
			return ZoneOffset.UTC;
		}

		@Override
		public Clock withZone(ZoneId zona) {
			return this;
		}

	}

	final RelojDePrueba reloj = new RelojDePrueba();

	final LimiteDeIntentos limite = new LimiteDeIntentos(reloj);

	void anotar(int veces) {
		for (int i = 0; i < veces; i++) {
			limite.anotar("ana@campo.com", IP);
		}
	}

	void seRechaza(String mensaje, String segundos) {
		assertThatExceptionOfType(DemasiadosIntentosException.class)
				.isThrownBy(() -> limite.anotar("ana@campo.com", IP)).satisfies(error -> {
					assertThat(error.getReason()).isEqualTo(mensaje);
					assertThat(error.getHeaders().getFirst("Retry-After")).isEqualTo(segundos);
				});
	}

	@Test
	void laEsperaTerminaALosQuinceMinutosAunqueSeInsista() {
		anotar(5);
		seRechaza("Demasiados intentos. Probá de nuevo en 15 minutos.", "900");

		reloj.avanzar(Duration.ofMinutes(14).plusSeconds(1));
		seRechaza("Demasiados intentos. Probá de nuevo en 1 minuto.", "59");

		reloj.avanzar(Duration.ofSeconds(59));
		anotar(5);
	}

	@Test
	void laEsperaSeCuentaDesdeElUltimoIntento() {
		anotar(4);
		reloj.avanzar(Duration.ofMinutes(10));
		anotar(1);

		reloj.avanzar(Duration.ofMinutes(10));
		seRechaza("Demasiados intentos. Probá de nuevo en 5 minutos.", "300");
	}

	@Test
	void muchosPedidosSimultaneosNoSalteanElLimite() throws Exception {
		int emails = 1000;
		Callable<Integer> probarTodos = () -> {
			int permitidos = 0;
			for (int i = 0; i < emails; i++) {
				try {
					limite.anotar("ana" + i + "@campo.com", IP);
					permitidos++;
				}
				catch (DemasiadosIntentosException error) {
					// rechazado: no suma
				}
			}
			return permitidos;
		};

		try (var hilos = Executors.newFixedThreadPool(16)) {
			int permitidos = 0;
			for (var resultado : hilos.invokeAll(Collections.nCopies(16, probarTodos))) {
				permitidos += resultado.get();
			}
			assertThat(permitidos).isEqualTo(5 * emails);
		}
	}

	@Test
	void alLlenarseOlvidaLoMasViejoYConservaLoReciente() {
		for (int i = 0; i < 5; i++) {
			limite.anotar("viejo@campo.com", IP);
		}
		anotar(1);
		for (int i = 0; i < LimiteDeIntentos.CAPACIDAD - 2; i++) {
			limite.anotar("inventado" + i + "@campo.com", IP);
		}
		anotar(4); // ya estaba anotada: no ocupa otro lugar y pasa a ser la más reciente

		assertThatExceptionOfType(DemasiadosIntentosException.class)
				.isThrownBy(() -> limite.anotar("viejo@campo.com", IP));
		limite.anotar("uno-mas@campo.com", IP); // no entra: sale el más viejo

		limite.anotar("viejo@campo.com", IP);
		seRechaza("Demasiados intentos. Probá de nuevo en 15 minutos.", "900");
	}

	@Test
	void unEmailQueFaltaOEsEnormeNoRompeNada() {
		assertThatCode(() -> limite.anotar(null, IP)).doesNotThrowAnyException();
		assertThatCode(() -> limite.anotar("a".repeat(1_000_000), IP)).doesNotThrowAnyException();
	}

}
