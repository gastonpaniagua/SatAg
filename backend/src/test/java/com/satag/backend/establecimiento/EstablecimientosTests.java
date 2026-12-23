package com.satag.backend.establecimiento;

import static com.satag.backend.UsuariosDePrueba.sesionDe;
import static org.assertj.core.api.Assertions.assertThat;
import static org.hamcrest.Matchers.contains;
import static org.hamcrest.Matchers.nullValue;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.csrf;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.delete;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.put;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.context.annotation.Import;
import org.springframework.http.MediaType;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.mock.web.MockHttpSession;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.ResultActions;
import org.springframework.test.web.servlet.request.MockHttpServletRequestBuilder;
import org.springframework.transaction.annotation.Transactional;

import com.satag.backend.TestcontainersConfiguration;

/** HU-16: establecimientos propios y aislamiento entre usuarios, contra PostGIS real. */
@Import(TestcontainersConfiguration.class)
@SpringBootTest
@AutoConfigureMockMvc
@Transactional
class EstablecimientosTests {

	static final String RUTA = "/api/establecimientos";

	@Autowired
	MockMvc mvc;

	@Autowired
	JdbcClient jdbc;

	MockHttpSession ana;

	MockHttpSession beto;

	@BeforeEach
	void dosUsuarios() throws Exception {
		ana = sesionDe(mvc, "ana@campo.com");
		beto = sesionDe(mvc, "beto@campo.com");
	}

	ResultActions enviar(MockHttpServletRequestBuilder pedido, MockHttpSession sesion, String nombre, String localidad)
			throws Exception {
		return mvc.perform(pedido.session(sesion).with(csrf()).contentType(MediaType.APPLICATION_JSON).content("""
				{"nombre": "%s", "localidad": "%s"}""".formatted(nombre, localidad)));
	}

	long crear(MockHttpSession sesion, String nombre) throws Exception {
		enviar(post(RUTA), sesion, nombre, "Arroyo Cabral").andExpect(status().isCreated());
		return jdbc.sql("SELECT max(id) FROM establecimiento WHERE nombre = ?").param(nombre).query(Long.class).single();
	}

	String nombreGuardado(long id) {
		return jdbc.sql("SELECT nombre FROM establecimiento WHERE id = ?").param(id).query(String.class).optional()
				.orElse(null);
	}

	@Test
	void ca1_altaEdicionYBaja() throws Exception {
		enviar(post(RUTA), ana, " La Juanita ", "Arroyo Cabral").andExpect(status().isCreated())
				.andExpect(jsonPath("$.nombre").value("La Juanita"))
				.andExpect(jsonPath("$.localidad").value("Arroyo Cabral"));
		long id = jdbc.sql("SELECT id FROM establecimiento").query(Long.class).single();

		enviar(put(RUTA + "/" + id), ana, "El Ombú", " ").andExpect(status().isOk());
		mvc.perform(get(RUTA + "/" + id).session(ana)).andExpect(status().isOk())
				.andExpect(jsonPath("$.nombre").value("El Ombú")).andExpect(jsonPath("$.localidad").value(nullValue()));
		assertThat(nombreGuardado(id)).isEqualTo("El Ombú");

		mvc.perform(delete(RUTA + "/" + id).session(ana).with(csrf())).andExpect(status().isNoContent());
		assertThat(nombreGuardado(id)).isNull();
	}

	@Test
	void ca1_ca2_cadaUnoListaSoloLosSuyosOrdenadosPorNombre() throws Exception {
		crear(ana, "La Juanita");
		crear(ana, "El Ombú");
		crear(beto, "Don Beto");

		mvc.perform(get(RUTA).session(ana)).andExpect(status().isOk())
				.andExpect(jsonPath("$[*].nombre", contains("El Ombú", "La Juanita")));
		mvc.perform(get(RUTA).session(beto)).andExpect(jsonPath("$[*].nombre", contains("Don Beto")));
	}

	@Test
	void ca2_nadieVeNiModificaNiBorraLosDeOtro() throws Exception {
		long deAna = crear(ana, "La Juanita");

		mvc.perform(get(RUTA + "/" + deAna).session(beto)).andExpect(status().isNotFound());
		enviar(put(RUTA + "/" + deAna), beto, "Robado", "").andExpect(status().isNotFound());
		mvc.perform(delete(RUTA + "/" + deAna).session(beto).with(csrf())).andExpect(status().isNotFound());

		assertThat(nombreGuardado(deAna)).isEqualTo("La Juanita");
	}

	@Test
	void ca2_elDuenoNoSePuedeElegirEnElPedido() throws Exception {
		long idDeAna = jdbc.sql("SELECT id FROM usuario WHERE email = 'ana@campo.com'").query(Long.class).single();

		mvc.perform(post(RUTA).session(beto).with(csrf()).contentType(MediaType.APPLICATION_JSON).content("""
				{"nombre": "Ajeno", "usuarioId": %d}""".formatted(idDeAna)));

		mvc.perform(get(RUTA).session(ana)).andExpect(jsonPath("$").isEmpty());
	}

	@Test
	void ca2_sinSesionNoSeAccede() throws Exception {
		mvc.perform(get(RUTA)).andExpect(status().isUnauthorized());
	}

	@Test
	void ca1_noSeBorraSiTieneLotes() throws Exception {
		long id = crear(ana, "La Juanita");
		jdbc.sql("""
				INSERT INTO lote (establecimiento_id, nombre, geom) VALUES (?, 'Lote 1', ST_GeomFromText(
				'POLYGON((-63.41 -32.53, -63.40 -32.53, -63.40 -32.52, -63.41 -32.52, -63.41 -32.53))', 4326))
				""").param(id).update();

		mvc.perform(delete(RUTA + "/" + id).session(ana).with(csrf())).andExpect(status().isConflict())
				.andExpect(jsonPath("$.detail").value("El establecimiento tiene lotes: primero hay que borrarlos"));
	}

	@Test
	void ca1_noSeRepiteElNombreAlCrear() throws Exception {
		crear(ana, "La Juanita");

		enviar(post(RUTA), ana, "La Juanita", "").andExpect(status().isConflict())
				.andExpect(jsonPath("$.detail").value("Ya tenés un establecimiento con ese nombre"));
	}

	@Test
	void ca1_noSeRepiteElNombreAlEditar() throws Exception {
		crear(ana, "La Juanita");
		long otro = crear(ana, "El Ombú");

		enviar(put(RUTA + "/" + otro), ana, "La Juanita", "").andExpect(status().isConflict());
	}

	@Test
	void ca1_elNombreEsObligatorio() throws Exception {
		enviar(post(RUTA), ana, " ", "").andExpect(status().isBadRequest())
				.andExpect(jsonPath("$.errores.nombre").value("El nombre es obligatorio"));
	}

}
