package com.satag.backend.comun;

import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.HttpMethod;
import org.springframework.http.HttpStatus;
import org.springframework.security.authentication.BadCredentialsException;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.config.annotation.web.configurers.CsrfConfigurer;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.security.web.SecurityFilterChain;
import org.springframework.security.web.authentication.HttpStatusEntryPoint;
import org.springframework.security.web.authentication.UsernamePasswordAuthenticationFilter;
import org.springframework.security.web.authentication.logout.HttpStatusReturningLogoutSuccessHandler;
import org.springframework.security.web.servlet.util.matcher.PathPatternRequestMatcher;
import org.springframework.web.servlet.HandlerExceptionResolver;

import com.satag.backend.usuario.DemasiadosIntentosException;
import com.satag.backend.usuario.LimiteDeIntentos;
import com.satag.backend.usuario.UsuarioAutenticado;

import jakarta.servlet.DispatcherType;
import jakarta.servlet.Filter;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

/** Sesión con cookie y protección CSRF (D26). Todo requiere iniciar sesión, salvo registrarse y entrar. La demo solo lee. */
@Configuration
class ConfiguracionSeguridad {

	private static final String RUTA_SESION = "/api/sesion";

	private static final String EMAIL = "email";

	@Bean
	SecurityFilterChain seguridad(HttpSecurity http, LimiteDeIntentos limite,
			@Qualifier("handlerExceptionResolver") HandlerExceptionResolver errores) throws Exception {
		return http
				.authorizeHttpRequests(rutas -> rutas
						// Sin esto, un 403 o un 404 se convertiría en 401 al armar la página de error.
						.dispatcherTypeMatchers(DispatcherType.ERROR).permitAll()
						.requestMatchers(HttpMethod.POST, "/api/usuarios", RUTA_SESION + "/demo").permitAll()
						.requestMatchers(HttpMethod.GET).authenticated()
						// Lo que no es una consulta modifica datos: una ruta nueva queda protegida sin tener que acordarse.
						.anyRequest().hasAuthority(UsuarioAutenticado.ESCRITURA))
				// El frontend lee la cookie XSRF-TOKEN y la devuelve en el encabezado X-XSRF-TOKEN.
				.csrf(CsrfConfigurer::spa)
				.formLogin(login -> login
						.loginProcessingUrl(RUTA_SESION)
						.usernameParameter(EMAIL)
						.passwordParameter("password")
						.successHandler((pedido, respuesta, usuario) -> {
							limite.olvidar(pedido.getParameter(EMAIL), pedido.getRemoteAddr());
							respuesta.setStatus(HttpStatus.NO_CONTENT.value());
						})
						.failureHandler((pedido, respuesta, error) -> {
							if (!(error instanceof BadCredentialsException)) {
								limite.olvidar(pedido.getParameter(EMAIL), pedido.getRemoteAddr());
							}
							errores.resolveException(pedido, respuesta, null, error);
						}))
				// Después del control CSRF: un pedido que otro sitio fuerza no gasta intentos.
				.addFilterBefore(limitarIntentos(limite, errores), UsernamePasswordAuthenticationFilter.class)
				.logout(salida -> salida
						.logoutRequestMatcher(PathPatternRequestMatcher.withDefaults().matcher(HttpMethod.DELETE, RUTA_SESION))
						.logoutSuccessHandler(new HttpStatusReturningLogoutSuccessHandler(HttpStatus.NO_CONTENT)))
				// Es una API: sin sesión responde 401, no redirige a una página de login.
				.exceptionHandling(e -> e.authenticationEntryPoint(new HttpStatusEntryPoint(HttpStatus.UNAUTHORIZED))
						.accessDeniedHandler((pedido, respuesta, error) -> {
							// Si ErroresApi no tiene un mensaje para este rechazo (por ejemplo, CSRF), va el 403 de siempre.
							if (errores.resolveException(pedido, respuesta, null, error) == null) {
								respuesta.sendError(HttpStatus.FORBIDDEN.value());
							}
						}))
				.requestCache(cache -> cache.disable())
				.build();
	}

	/** No es un bean: Spring Boot lo registraría también fuera de la cadena de seguridad y contaría doble. */
	private static Filter limitarIntentos(LimiteDeIntentos limite, HandlerExceptionResolver errores) {
		var esInicioDeSesion = PathPatternRequestMatcher.withDefaults().matcher(HttpMethod.POST, RUTA_SESION);
		return (pedido, respuesta, cadena) -> {
			var http = (HttpServletRequest) pedido;
			if (esInicioDeSesion.matches(http)) {
				try {
					limite.anotar(http.getParameter(EMAIL), http.getRemoteAddr());
				}
				catch (DemasiadosIntentosException error) {
					errores.resolveException(http, (HttpServletResponse) respuesta, null, error);
					return;
				}
			}
			cadena.doFilter(pedido, respuesta);
		};
	}

	@Bean
	PasswordEncoder codificadorDePasswords() {
		return new BCryptPasswordEncoder();
	}

}
