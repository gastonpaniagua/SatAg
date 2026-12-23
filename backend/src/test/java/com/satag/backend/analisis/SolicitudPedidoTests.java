package com.satag.backend.analisis;

import static org.assertj.core.api.Assertions.assertThatCode;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import java.time.LocalDate;

import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;

import com.satag.backend.comun.DatoInvalidoException;

/** HU-18: reglas del rango de fechas, con un "hoy" fijo. */
class SolicitudPedidoTests {

	static final LocalDate HOY = LocalDate.parse("2026-12-23");

	static SolicitudPedido rango(String desde, String hasta) {
		return new SolicitudPedido(LocalDate.parse(desde), LocalDate.parse(hasta));
	}

	@ParameterizedTest
	@CsvSource({ "2026-12-23, 2026-12-23", "2025-12-23, 2026-12-23" }) // un solo día (hoy) y el máximo: 366 días
	void aceptaLosExtremos(String desde, String hasta) {
		assertThatCode(() -> rango(desde, hasta).validar(HOY)).doesNotThrowAnyException();
	}

	@ParameterizedTest
	@CsvSource({
			"2026-09-30, 2026-09-01, anterior o igual",
			"2026-12-01, 2026-12-24, futura",
			"2025-12-22, 2026-12-23, hasta 366 días" })
	void rechazaRangosInvalidos(String desde, String hasta, String mensaje) {
		assertThatThrownBy(() -> rango(desde, hasta).validar(HOY))
				.isInstanceOf(DatoInvalidoException.class).hasMessageContaining(mensaje);
	}

}
