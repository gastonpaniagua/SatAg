package com.satag.backend.establecimiento;

import java.util.List;

import org.springframework.http.HttpStatus;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

import com.satag.backend.usuario.UsuarioAutenticado;

import jakarta.validation.Valid;

/** El dueño sale siempre de la sesión, nunca del pedido. */
@RestController
@RequestMapping("/api/establecimientos")
class EstablecimientoController {

	private final EstablecimientoService establecimientos;

	EstablecimientoController(EstablecimientoService establecimientos) {
		this.establecimientos = establecimientos;
	}

	@GetMapping
	List<EstablecimientoRespuesta> listar(@AuthenticationPrincipal UsuarioAutenticado usuario) {
		return establecimientos.listar(usuario.getId()).stream().map(EstablecimientoRespuesta::de).toList();
	}

	@GetMapping("/{id}")
	EstablecimientoRespuesta ver(@PathVariable Long id, @AuthenticationPrincipal UsuarioAutenticado usuario) {
		return EstablecimientoRespuesta.de(establecimientos.buscar(id, usuario.getId()));
	}

	@PostMapping
	@ResponseStatus(HttpStatus.CREATED)
	EstablecimientoRespuesta crear(@Valid @RequestBody EstablecimientoPedido pedido,
			@AuthenticationPrincipal UsuarioAutenticado usuario) {
		return EstablecimientoRespuesta.de(establecimientos.crear(pedido, usuario.getId()));
	}

	@PutMapping("/{id}")
	EstablecimientoRespuesta editar(@PathVariable Long id, @Valid @RequestBody EstablecimientoPedido pedido,
			@AuthenticationPrincipal UsuarioAutenticado usuario) {
		return EstablecimientoRespuesta.de(establecimientos.editar(id, pedido, usuario.getId()));
	}

	@DeleteMapping("/{id}")
	@ResponseStatus(HttpStatus.NO_CONTENT)
	void borrar(@PathVariable Long id, @AuthenticationPrincipal UsuarioAutenticado usuario) {
		establecimientos.borrar(id, usuario.getId());
	}

}
