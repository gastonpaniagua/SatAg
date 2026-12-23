package com.satag.backend.analisis;

import java.time.LocalDate;
import java.time.OffsetDateTime;

/**
 * Un pedido y su avance. "hecha" significa que ya se buscaron las imágenes: el análisis de cada una puede seguir en
 * curso, y por eso se informa cuántas hay en el rango y cuántas terminaron.
 */
record Solicitud(Long id, Long loteId, LocalDate desde, LocalDate hasta, String estado, String errorMensaje,
		OffsetDateTime creadoEn, int imagenes, int imagenesTerminadas) {
}
