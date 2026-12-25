package com.satag.backend.analisis;

import java.time.LocalDate;
import java.time.OffsetDateTime;

/** Una imagen de un lote. "resultado" es null hasta que el estado es "hecho". */
record Analisis(Long id, LocalDate fecha, String estado, String errorMensaje, Resultado resultado) {

	record Resultado(String imagenId, OffsetDateTime adquiridaEn, double porcentajeValido, double ndviMedia,
			double ndviDesvio, double ndviP10, double ndviP50, double ndviP90, int zonas, Limites limitesMapa) {
	}

	/** Caja del mapa PNG en EPSG:4326, para superponerlo en Leaflet. */
	record Limites(double sur, double oeste, double norte, double este) {
	}

}
