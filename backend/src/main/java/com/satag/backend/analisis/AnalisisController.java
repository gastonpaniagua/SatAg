package com.satag.backend.analisis;

import java.util.List;

import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.server.ResponseStatusException;

import com.satag.backend.usuario.UsuarioAutenticado;

@RestController
class AnalisisController {

	private final AnalisisRepository analisis;

	private final SolicitudRepository solicitudes;

	AnalisisController(AnalisisRepository analisis, SolicitudRepository solicitudes) {
		this.analisis = analisis;
		this.solicitudes = solicitudes;
	}

	@GetMapping("/api/lotes/{loteId}/analisis")
	List<Analisis> listar(@PathVariable Long loteId, @AuthenticationPrincipal UsuarioAutenticado usuario) {
		if (!solicitudes.existeLote(loteId, usuario.getId())) {
			throw noExiste("No existe ese lote");
		}
		return analisis.listar(loteId, usuario.getId());
	}

	@GetMapping(path = "/api/analisis/{id}/zonas", produces = "application/geo+json")
	String zonas(@PathVariable Long id, @AuthenticationPrincipal UsuarioAutenticado usuario) {
		return analisis.zonas(id, usuario.getId()).orElseThrow(AnalisisController::sinResultado);
	}

	@GetMapping(path = "/api/analisis/{id}/mapa", produces = MediaType.IMAGE_PNG_VALUE)
	byte[] mapa(@PathVariable Long id, @AuthenticationPrincipal UsuarioAutenticado usuario) {
		return analisis.mapa(id, usuario.getId()).orElseThrow(AnalisisController::sinResultado);
	}

	private static ResponseStatusException sinResultado() {
		return noExiste("No existe un resultado para ese análisis");
	}

	private static ResponseStatusException noExiste(String detalle) {
		return new ResponseStatusException(HttpStatus.NOT_FOUND, detalle);
	}

}
