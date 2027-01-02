package com.satag.backend.usuario;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.csrf;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.delete;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.request;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.context.annotation.Import;
import org.springframework.http.HttpMethod;
import org.springframework.http.MediaType;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.mock.web.MockHttpSession;
import org.springframework.security.core.context.SecurityContext;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.transaction.annotation.Transactional;

import com.satag.backend.TestcontainersConfiguration;
import com.satag.backend.UsuariosDePrueba;

/** HU-27: entrar a la demo sin contraseña y solo para mirar, contra PostGIS real. Las cookies se prueban en SesionPorHttpTests. */
@Import(TestcontainersConfiguration.class)
// Con mayúsculas y espacios: se compara igual que al iniciar sesión.
@SpringBootTest(properties = "satag.demo.email= Demo@Satag.example ")
@AutoConfigureMockMvc
@Transactional
class DemoTests {

	static final String DEMO = "demo@satag.example";

	@Autowired
	MockMvc mvc;

	@Autowired
	JdbcClient jdbc;

	/** Crea la cuenta de la demo, con un lote, y devuelve la sesión que se abre con su contraseña. */
	MockHttpSession crearDemo() throws Exception {
		MockHttpSession conPassword = UsuariosDePrueba.sesionDe(mvc, DEMO);
		jdbc.sql("""
				WITH e AS (INSERT INTO establecimiento (usuario_id, nombre)
				    SELECT id, 'Campo' FROM usuario WHERE email = :email RETURNING id)
				INSERT INTO lote (establecimiento_id, nombre, geom)
				SELECT id, 'Lote', ST_MakeEnvelope(-63.41, -32.53, -63.40, -32.52, 4326) FROM e
				""").param("email", DEMO).update();
		return conPassword;
	}

	MockHttpSession entrarSinPassword() throws Exception {
		return (MockHttpSession) mvc.perform(post("/api/sesion/demo").with(csrf())).andExpect(status().isNoContent())
				.andReturn().getRequest().getSession(false);
	}

	long id(String tabla) {
		return jdbc.sql("""
				SELECT %s.id FROM establecimiento JOIN lote ON lote.establecimiento_id = establecimiento.id
				JOIN usuario ON usuario.id = usuario_id WHERE email = :email""".formatted(tabla))
				.param("email", DEMO).query(Long.class).single();
	}

	@Test
	void entraSinContrasenaMiraLosDatosYSale() throws Exception {
		crearDemo();

		MockHttpSession sesion = entrarSinPassword();

		var guardado = (SecurityContext) sesion.getAttribute("SPRING_SECURITY_CONTEXT");
		assertThat(((UsuarioAutenticado) guardado.getAuthentication().getPrincipal()).getPassword()).isNull();
		mvc.perform(get("/api/sesion").session(sesion)).andExpect(status().isOk())
				.andExpect(jsonPath("$.email").value(DEMO)).andExpect(jsonPath("$.soloLectura").value(true));
		mvc.perform(get("/api/establecimientos/" + id("establecimiento") + "/lotes").session(sesion))
				.andExpect(status().isOk()).andExpect(jsonPath("$[0].nombre").value("Lote"));
		mvc.perform(delete("/api/sesion").session(sesion).with(csrf())).andExpect(status().isNoContent());
		assertThat(sesion.isInvalid()).isTrue();
	}

	@Test
	void noPuedeModificarNadaNiEntrandoConLaContrasena() throws Exception {
		MockHttpSession conPassword = crearDemo();
		MockHttpSession sinPassword = entrarSinPassword();
		String establecimiento = "/api/establecimientos/" + id("establecimiento");
		String lote = "/api/lotes/" + id("lote");

		for (MockHttpSession sesion : new MockHttpSession[] { conPassword, sinPassword }) {
			rechaza(sesion, HttpMethod.POST, "/api/establecimientos");
			rechaza(sesion, HttpMethod.PUT, establecimiento);
			rechaza(sesion, HttpMethod.DELETE, establecimiento);
			rechaza(sesion, HttpMethod.POST, establecimiento + "/lotes");
			rechaza(sesion, HttpMethod.PUT, lote);
			rechaza(sesion, HttpMethod.DELETE, lote);
			rechaza(sesion, HttpMethod.POST, lote + "/solicitudes");
		}
		assertThat(id("lote")).isPositive(); // sigue ahí
	}

	void rechaza(MockHttpSession sesion, HttpMethod metodo, String ruta) throws Exception {
		mvc.perform(request(metodo, ruta).session(sesion).with(csrf()).contentType(MediaType.APPLICATION_JSON).content("{}"))
				.andExpect(status().isForbidden()).andExpect(jsonPath("$.detail")
						.value("La demo es de solo lectura. Creá tu cuenta para cargar tus lotes."));
	}

	@Test
	void lasDemasCuentasSiguenPudiendoModificar() throws Exception {
		MockHttpSession ana = UsuariosDePrueba.sesionDe(mvc, "ana@campo.com");

		mvc.perform(get("/api/sesion").session(ana)).andExpect(jsonPath("$.soloLectura").value(false));
		mvc.perform(post("/api/establecimientos").session(ana).with(csrf()).contentType(MediaType.APPLICATION_JSON)
				.content("""
						{"nombre": "Campo de Ana"}""")).andExpect(status().isCreated());
	}

	@Test
	void sinTokenCsrfNoEntra() throws Exception {
		crearDemo();

		var sesion = new MockHttpSession();
		mvc.perform(post("/api/sesion/demo").session(sesion)).andExpect(status().isForbidden());

		mvc.perform(get("/api/sesion").session(sesion)).andExpect(status().isUnauthorized());
	}

	@Test
	void siLaCuentaNoExisteInformaQueNoHayDemo() throws Exception {
		mvc.perform(post("/api/sesion/demo").with(csrf())).andExpect(status().isNotFound())
				.andExpect(jsonPath("$.detail").value("La demo no está disponible"));
	}

}
