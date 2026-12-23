package com.satag.backend.lote;

import java.util.List;

import org.springframework.http.HttpStatus;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

import com.satag.backend.usuario.UsuarioAutenticado;

import jakarta.validation.Valid;

@RestController
class LoteController {

	private final LoteService lotes;

	LoteController(LoteService lotes) {
		this.lotes = lotes;
	}

	@GetMapping("/api/establecimientos/{establecimientoId}/lotes")
	List<Lote> listar(@PathVariable Long establecimientoId, @AuthenticationPrincipal UsuarioAutenticado usuario) {
		return lotes.listar(establecimientoId, usuario.getId());
	}

	@PostMapping("/api/establecimientos/{establecimientoId}/lotes")
	@ResponseStatus(HttpStatus.CREATED)
	Lote crear(@PathVariable Long establecimientoId, @Valid @RequestBody LotePedido pedido,
			@AuthenticationPrincipal UsuarioAutenticado usuario) {
		return lotes.crear(establecimientoId, pedido, usuario.getId());
	}

	@GetMapping("/api/lotes/{id}")
	Lote ver(@PathVariable Long id, @AuthenticationPrincipal UsuarioAutenticado usuario) {
		return lotes.buscar(id, usuario.getId());
	}

	@PutMapping("/api/lotes/{id}")
	Lote editar(@PathVariable Long id, @Valid @RequestBody LotePedido pedido,
			@AuthenticationPrincipal UsuarioAutenticado usuario) {
		return lotes.editar(id, pedido, usuario.getId());
	}

	@DeleteMapping("/api/lotes/{id}")
	@ResponseStatus(HttpStatus.NO_CONTENT)
	void borrar(@PathVariable Long id, @AuthenticationPrincipal UsuarioAutenticado usuario) {
		lotes.borrar(id, usuario.getId());
	}

}
