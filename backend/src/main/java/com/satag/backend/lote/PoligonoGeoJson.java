package com.satag.backend.lote;

import java.util.List;

import com.satag.backend.comun.DatoInvalidoException;

/** Geometría "Polygon" de GeoJSON: una lista de anillos, cada uno con puntos [longitud, latitud]. */
record PoligonoGeoJson(String type, List<List<List<Double>>> coordinates) {

	// Rectángulo aproximado de la provincia de Córdoba: el mismo que usa el procesamiento (satag/lotes.py).
	private static final double LON_MIN = -66.0, LON_MAX = -61.5, LAT_MIN = -35.1, LAT_MAX = -29.4;

	/** Controla lo que el procesamiento necesita. Que los lados no se crucen lo controla la base (ST_IsValid). */
	void validar() {
		exigir("Polygon".equals(type) && coordinates != null && !coordinates.isEmpty(),
				"Se espera un polígono (GeoJSON de tipo Polygon)");
		exigir(coordinates.size() == 1, "El polígono tiene huecos interiores; por ahora no se soportan");
		List<List<Double>> anillo = coordinates.getFirst();
		exigir(anillo != null && anillo.size() >= 4, "El polígono necesita al menos 3 vértices");
		for (List<Double> punto : anillo) {
			exigir(punto != null && punto.size() == 2 && punto.get(0) != null && punto.get(1) != null,
					"Cada punto tiene que ser [longitud, latitud]");
			exigir(punto.get(0) >= LON_MIN && punto.get(0) <= LON_MAX && punto.get(1) >= LAT_MIN && punto.get(1) <= LAT_MAX,
					"El polígono está fuera de Córdoba. ¿Están invertidas las coordenadas? Van como [longitud, latitud]");
		}
		exigir(anillo.getFirst().equals(anillo.getLast()), "El polígono no está cerrado: el último punto debe repetir el primero");
	}

	private static void exigir(boolean condicion, String mensaje) {
		if (!condicion) {
			throw new DatoInvalidoException("geometria", mensaje);
		}
	}

}
