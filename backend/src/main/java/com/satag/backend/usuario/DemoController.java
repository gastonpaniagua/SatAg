package com.satag.backend.usuario;

import java.util.List;

import org.springframework.http.HttpStatus;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.context.SecurityContextImpl;
import org.springframework.security.web.authentication.session.ChangeSessionIdAuthenticationStrategy;
import org.springframework.security.web.authentication.session.CompositeSessionAuthenticationStrategy;
import org.springframework.security.web.authentication.session.SessionAuthenticationStrategy;
import org.springframework.security.web.context.HttpSessionSecurityContextRepository;
import org.springframework.security.web.context.SecurityContextRepository;
import org.springframework.security.web.csrf.CookieCsrfTokenRepository;
import org.springframework.security.web.csrf.CsrfAuthenticationStrategy;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

/** Abre la sesión de la demo sin contraseña (HU-27). */
@RestController
class DemoController {

	private final UsuarioService usuarios;

	/** Lo mismo que hace Spring Security al entrar con contraseña: cambia el id de la sesión y el token CSRF. */
	private final SessionAuthenticationStrategy alEntrar = new CompositeSessionAuthenticationStrategy(
			List.of(new ChangeSessionIdAuthenticationStrategy(),
					new CsrfAuthenticationStrategy(CookieCsrfTokenRepository.withHttpOnlyFalse())));

	private final SecurityContextRepository sesiones = new HttpSessionSecurityContextRepository();

	DemoController(UsuarioService usuarios) {
		this.usuarios = usuarios;
	}

	@PostMapping("/api/sesion/demo")
	@ResponseStatus(HttpStatus.NO_CONTENT)
	void entrar(HttpServletRequest pedido, HttpServletResponse respuesta) {
		UsuarioAutenticado demo = usuarios.demo();
		demo.eraseCredentials(); // el hash de la contraseña no queda en la sesión
		var autenticacion = UsernamePasswordAuthenticationToken.authenticated(demo, null, demo.getAuthorities());
		alEntrar.onAuthentication(autenticacion, pedido, respuesta);
		sesiones.saveContext(new SecurityContextImpl(autenticacion), pedido, respuesta);
	}

}
