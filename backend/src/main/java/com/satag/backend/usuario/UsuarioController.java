package com.satag.backend.usuario;

import org.springframework.http.HttpStatus;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

import jakarta.validation.Valid;

/** Registro y usuario actual. Iniciar y cerrar sesión los resuelve Spring Security (ConfiguracionSeguridad). */
@RestController
class UsuarioController {

	private final UsuarioService usuarios;

	UsuarioController(UsuarioService usuarios) {
		this.usuarios = usuarios;
	}

	@PostMapping("/api/usuarios")
	@ResponseStatus(HttpStatus.CREATED)
	UsuarioRespuesta registrar(@Valid @RequestBody RegistroPedido pedido) {
		Usuario usuario = usuarios.registrar(pedido);
		return new UsuarioRespuesta(usuario.getId(), usuario.getEmail(), usuario.getNombre(), false);
	}

	@GetMapping("/api/sesion")
	UsuarioRespuesta actual(@AuthenticationPrincipal UsuarioAutenticado usuario) {
		return new UsuarioRespuesta(usuario.getId(), usuario.getUsername(), usuario.getNombre(), usuario.isSoloLectura());
	}

}
