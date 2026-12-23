package com.satag.backend.analisis;

import java.time.LocalDate;
import java.time.temporal.ChronoUnit;

import com.satag.backend.comun.DatoInvalidoException;

import jakarta.validation.constraints.NotNull;

/** Rango de fechas a analizar, en UTC y con los dos extremos incluidos. */
record SolicitudPedido(
		@NotNull(message = "La fecha inicial es obligatoria") LocalDate desde,
		@NotNull(message = "La fecha final es obligatoria") LocalDate hasta) {

	/** Un año trae unas 90 imágenes por lote: el límite evita pedidos enormes por error. */
	static final int MAXIMO_DIAS = 366;

	void validar(LocalDate hoy) {
		if (desde.isAfter(hasta)) {
			throw new DatoInvalidoException("desde", "La fecha inicial tiene que ser anterior o igual a la final");
		}
		if (hasta.isAfter(hoy)) {
			throw new DatoInvalidoException("hasta", "La fecha final no puede ser futura");
		}
		if (ChronoUnit.DAYS.between(desde, hasta) + 1 > MAXIMO_DIAS) {
			throw new DatoInvalidoException("desde", "El rango puede tener hasta " + MAXIMO_DIAS + " días");
		}
	}

}
