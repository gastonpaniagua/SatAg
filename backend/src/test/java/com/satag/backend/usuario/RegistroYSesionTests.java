package com.satag.backend.usuario;

import static org.assertj.core.api.Assertions.assertThat;
import static org.hamcrest.Matchers.containsString;
import static org.hamcrest.Matchers.not;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.csrf;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.delete;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.content;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.header;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.context.annotation.Import;
import org.springframework.http.MediaType;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.mock.web.MockHttpSession;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.ResultActions;
import org.springframework.transaction.annotation.Transactional;

import com.satag.backend.TestcontainersConfiguration;

/** HU-15: registro e inicio de sesión, contra PostGIS real. */
@Import(TestcontainersConfiguration.class)
@SpringBootTest
@AutoConfigureMockMvc
@Transactional
class RegistroYSesionTests {

	static final String PASSWORD = "clave-de-prueba";

	@Autowired
	MockMvc mvc;

	@Autowired
	JdbcClient jdbc;

	ResultActions registrar(String email, String password, String nombre) throws Exception {
		String json = """
				{"email": "%s", "password": "%s", "nombre": "%s"}""".formatted(email, password, nombre);
		return mvc.perform(post("/api/usuarios").with(csrf()).contentType(MediaType.APPLICATION_JSON).content(json));
	}

	ResultActions entrar(String email, String password) throws Exception {
		return mvc.perform(post("/api/sesion").with(csrf()).param("email", email).param("password", password));
	}

	@Test
	void ca1_seRegistraConLaContrasenaHasheada() throws Exception {
		registrar("Ana@Campo.com", PASSWORD, " Ana ").andExpect(status().isCreated())
				.andExpect(jsonPath("$.email").value("ana@campo.com"))
				.andExpect(jsonPath("$.nombre").value("Ana"))
				.andExpect(content().string(not(containsString("assword"))));

		String hash = jdbc.sql("SELECT password_hash FROM usuario WHERE email = 'ana@campo.com'").query(String.class).single();
		assertThat(hash).startsWith("$2a$10$").doesNotContain(PASSWORD);
	}

	@Test
	void ca1_entraYSaleConEmailYContrasena() throws Exception {
		registrar("ana@campo.com", PASSWORD, "Ana");

		var sesion = (MockHttpSession) entrar("ANA@campo.com", PASSWORD).andExpect(status().isNoContent())
				.andReturn().getRequest().getSession(false);

		mvc.perform(get("/api/sesion").session(sesion)).andExpect(status().isOk())
				.andExpect(jsonPath("$.email").value("ana@campo.com")).andExpect(jsonPath("$.nombre").value("Ana"));

		mvc.perform(delete("/api/sesion").session(sesion).with(csrf())).andExpect(status().isNoContent());
		assertThat(sesion.isInvalid()).isTrue();
	}

	@ParameterizedTest
	@CsvSource({ "ana@campo.com, otra-clave", "nadie@campo.com, clave-de-prueba" })
	void ca1_elMensajeNoRevelaSiFallaElEmailOLaContrasena(String email, String password) throws Exception {
		registrar("ana@campo.com", PASSWORD, "Ana");

		entrar(email, password).andExpect(status().isUnauthorized())
				.andExpect(jsonPath("$.detail").value("Email o contraseña incorrectos"));
	}

	/** Cada test usa su propia IP: el límite vive en memoria y no se deshace con la transacción. */
	ResultActions entrarDesde(String ip, String email, String password) throws Exception {
		return mvc.perform(post("/api/sesion").with(csrf()).with(pedido -> {
			pedido.setRemoteAddr(ip);
			return pedido;
		}).param("email", email).param("password", password));
	}

	@Test
	void despuesDeCincoFallasHayQueEsperarAunqueLaContrasenaSeaCorrecta() throws Exception {
		registrar("ana@campo.com", PASSWORD, "Ana");
		for (int i = 0; i < 5; i++) {
			entrarDesde("203.0.113.1", "ana@campo.com", "otra-clave").andExpect(status().isUnauthorized());
		}

		var rechazado = entrarDesde("203.0.113.1", " ANA@campo.com", PASSWORD).andExpect(status().isTooManyRequests())
				.andExpect(header().exists("Retry-After"))
				.andExpect(jsonPath("$.detail").value("Demasiados intentos. Probá de nuevo en 15 minutos."));
		assertThat(rechazado.andReturn().getRequest().getSession(false)).isNull(); // no alcanza con avisar: no entra
		// Desde otra conexión, la dueña de la cuenta sigue entrando.
		entrarDesde("203.0.113.2", "ana@campo.com", PASSWORD).andExpect(status().isNoContent());
	}

	@Test
	void entrarBienVuelveLaCuentaACero() throws Exception {
		registrar("ana@campo.com", PASSWORD, "Ana");
		for (int vuelta = 0; vuelta < 2; vuelta++) {
			for (int i = 0; i < 4; i++) {
				entrarDesde("203.0.113.3", "ana@campo.com", "otra-clave").andExpect(status().isUnauthorized());
			}
			entrarDesde("203.0.113.3", "ana@campo.com", PASSWORD).andExpect(status().isNoContent());
		}
	}

	@Test
	void siFallaLaBaseInformaElErrorYNoGastaIntentos() throws Exception {
		jdbc.sql("ALTER TABLE usuario RENAME TO usuario_rota").update(); // se deshace al terminar el test

		for (int i = 0; i < 6; i++) {
			entrarDesde("203.0.113.4", "ana@campo.com", PASSWORD).andExpect(status().isInternalServerError())
					.andExpect(jsonPath("$.detail").value("No se pudo iniciar sesión. Probá de nuevo en un rato."));
		}
	}

	@Test
	void sinTokenCsrfNoGastaIntentos() throws Exception {
		for (int i = 0; i < 5; i++) {
			mvc.perform(post("/api/sesion").with(pedido -> {
				pedido.setRemoteAddr("203.0.113.5");
				return pedido;
			}).param("email", "ana@campo.com").param("password", "x")).andExpect(status().isForbidden());
		}

		entrarDesde("203.0.113.5", "ana@campo.com", "x").andExpect(status().isUnauthorized());
	}

	@Test
	void noSeRegistraDosVecesElMismoEmail() throws Exception {
		registrar("ana@campo.com", PASSWORD, "Ana");

		registrar("ANA@campo.com", PASSWORD, "Otra").andExpect(status().isConflict())
				.andExpect(jsonPath("$.detail").value("Ya existe una cuenta con ese email"));
	}

	@ParameterizedTest
	@CsvSource({
			"no-es-un-email, clave-de-prueba, Ana, email",
			"ana@campo.com, 1234567, Ana, password",
			"ana@campo.com, clave-de-prueba, ' ', nombre",
			// 37 letras, pero 74 bytes
			"ana@campo.com, ñññññññññññññññññññññññññññññññññññññ, Ana, password" })
	void informaQueDatoEsInvalido(String email, String password, String nombre, String campo) throws Exception {
		registrar(email, password, nombre).andExpect(status().isBadRequest())
				.andExpect(jsonPath("$.errores.length()").value(1))
				.andExpect(jsonPath("$.errores." + campo).isNotEmpty());
	}

	@Test
	void sinConfigurarLaDemoNadieEntraSinContrasena() throws Exception {
		registrar("demo@satag.example", PASSWORD, "Demo");

		mvc.perform(post("/api/sesion/demo").with(csrf())).andExpect(status().isNotFound());
	}

	@Test
	void sinTokenCsrfNoSePuedeEntrarNiRegistrarse() throws Exception {
		mvc.perform(post("/api/sesion").param("email", "ana@campo.com").param("password", PASSWORD))
				.andExpect(status().isForbidden());
		mvc.perform(post("/api/usuarios").contentType(MediaType.APPLICATION_JSON).content("{}"))
				.andExpect(status().isForbidden());
	}

}
