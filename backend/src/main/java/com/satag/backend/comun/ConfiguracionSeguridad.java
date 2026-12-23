package com.satag.backend.comun;

import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.HttpMethod;
import org.springframework.http.HttpStatus;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.config.annotation.web.configurers.CsrfConfigurer;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.security.web.SecurityFilterChain;
import org.springframework.security.web.authentication.HttpStatusEntryPoint;
import org.springframework.security.web.authentication.logout.HttpStatusReturningLogoutSuccessHandler;
import org.springframework.security.web.servlet.util.matcher.PathPatternRequestMatcher;
import org.springframework.web.servlet.HandlerExceptionResolver;

import jakarta.servlet.DispatcherType;

/** Sesión con cookie y protección CSRF (D26). Todo requiere iniciar sesión, salvo registrarse y entrar. */
@Configuration
class ConfiguracionSeguridad {

	@Bean
	SecurityFilterChain seguridad(HttpSecurity http,
			@Qualifier("handlerExceptionResolver") HandlerExceptionResolver errores) throws Exception {
		return http
				.authorizeHttpRequests(rutas -> rutas
						// Sin esto, un 403 o un 404 se convertiría en 401 al armar la página de error.
						.dispatcherTypeMatchers(DispatcherType.ERROR).permitAll()
						.requestMatchers(HttpMethod.POST, "/api/usuarios").permitAll()
						.anyRequest().authenticated())
				// El frontend lee la cookie XSRF-TOKEN y la devuelve en el encabezado X-XSRF-TOKEN.
				.csrf(CsrfConfigurer::spa)
				.formLogin(login -> login
						.loginProcessingUrl("/api/sesion")
						.usernameParameter("email")
						.passwordParameter("password")
						.successHandler((pedido, respuesta, usuario) -> respuesta.setStatus(HttpStatus.NO_CONTENT.value()))
						.failureHandler((pedido, respuesta, error) -> errores.resolveException(pedido, respuesta, null, error)))
				.logout(salida -> salida
						.logoutRequestMatcher(PathPatternRequestMatcher.withDefaults().matcher(HttpMethod.DELETE, "/api/sesion"))
						.logoutSuccessHandler(new HttpStatusReturningLogoutSuccessHandler(HttpStatus.NO_CONTENT)))
				// Es una API: sin sesión responde 401, no redirige a una página de login.
				.exceptionHandling(e -> e.authenticationEntryPoint(new HttpStatusEntryPoint(HttpStatus.UNAUTHORIZED)))
				.requestCache(cache -> cache.disable())
				.build();
	}

	@Bean
	PasswordEncoder codificadorDePasswords() {
		return new BCryptPasswordEncoder();
	}

}
