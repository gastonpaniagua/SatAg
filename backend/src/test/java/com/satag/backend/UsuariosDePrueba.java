package com.satag.backend;

import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.csrf;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import org.springframework.http.MediaType;
import org.springframework.mock.web.MockHttpSession;
import org.springframework.test.web.servlet.MockMvc;

/** Registra un usuario por la API e inicia su sesión, como lo haría una persona. */
public final class UsuariosDePrueba {

	private static final String PASSWORD = "clave-de-prueba";

	private UsuariosDePrueba() {
	}

	public static MockHttpSession sesionDe(MockMvc mvc, String email) throws Exception {
		mvc.perform(post("/api/usuarios").with(csrf()).contentType(MediaType.APPLICATION_JSON).content("""
				{"email": "%s", "password": "%s", "nombre": "Prueba"}""".formatted(email, PASSWORD)))
				.andExpect(status().isCreated());
		return (MockHttpSession) mvc
				.perform(post("/api/sesion").with(csrf()).param("email", email).param("password", PASSWORD))
				.andExpect(status().isNoContent()).andReturn().getRequest().getSession(false);
	}

}
