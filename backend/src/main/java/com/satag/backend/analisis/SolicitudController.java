package com.satag.backend.analisis;

import java.time.LocalDate;
import java.time.ZoneOffset;
import java.util.List;

import org.springframework.http.HttpStatus;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.server.ResponseStatusException;

import com.satag.backend.usuario.UsuarioAutenticado;

import jakarta.validation.Valid;

/** Deja el pedido en la base: lo procesa el worker de Python, no esta API (D1). */
@RestController
class SolicitudController {

	private final SolicitudRepository solicitudes;

	SolicitudController(SolicitudRepository solicitudes) {
		this.solicitudes = solicitudes;
	}

	@PostMapping("/api/lotes/{loteId}/solicitudes")
	@ResponseStatus(HttpStatus.CREATED)
	Solicitud pedir(@PathVariable Long loteId, @Valid @RequestBody SolicitudPedido pedido,
			@AuthenticationPrincipal UsuarioAutenticado usuario) {
		pedido.validar(LocalDate.now(ZoneOffset.UTC));
		return solicitudes.crear(loteId, pedido, usuario.getId()).orElseThrow(() -> noExiste("ese lote"));
	}

	@GetMapping("/api/lotes/{loteId}/solicitudes")
	List<Solicitud> listar(@PathVariable Long loteId, @AuthenticationPrincipal UsuarioAutenticado usuario) {
		if (!solicitudes.existeLote(loteId, usuario.getId())) {
			throw noExiste("ese lote");
		}
		return solicitudes.listar(loteId, usuario.getId());
	}

	@GetMapping("/api/solicitudes/{id}")
	Solicitud ver(@PathVariable Long id, @AuthenticationPrincipal UsuarioAutenticado usuario) {
		return solicitudes.buscar(id, usuario.getId()).orElseThrow(() -> noExiste("esa solicitud"));
	}

	private static ResponseStatusException noExiste(String que) {
		return new ResponseStatusException(HttpStatus.NOT_FOUND, "No existe " + que);
	}

}
