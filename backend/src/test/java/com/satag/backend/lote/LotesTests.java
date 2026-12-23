package com.satag.backend.lote;

import static com.satag.backend.UsuariosDePrueba.sesionDe;
import static org.assertj.core.api.Assertions.assertThat;
import static org.hamcrest.Matchers.closeTo;
import static org.hamcrest.Matchers.contains;
import static org.hamcrest.Matchers.containsString;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.csrf;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.delete;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.put;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import java.nio.file.Path;
import java.util.List;

import org.junit.jupiter.api.BeforeEach;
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
import org.springframework.test.web.servlet.request.MockHttpServletRequestBuilder;
import org.springframework.transaction.annotation.Transactional;

import com.satag.backend.TestcontainersConfiguration;

import tools.jackson.databind.json.JsonMapper;

/** HU-17: lotes con su polígono, contra PostGIS real. */
@Import(TestcontainersConfiguration.class)
@SpringBootTest
@AutoConfigureMockMvc
@Transactional
class LotesTests {

	static final String CUADRADO = anillo("[-63.41,-32.53],[-63.40,-32.53],[-63.40,-32.52],[-63.41,-32.52],[-63.41,-32.53]");

	@Autowired
	MockMvc mvc;

	@Autowired
	JdbcClient jdbc;

	@Autowired
	JsonMapper json;

	MockHttpSession ana;

	MockHttpSession beto;

	long campoDeAna;

	static String anillo(String puntos) {
		return "{\"type\":\"Polygon\",\"coordinates\":[[" + puntos + "]]}";
	}

	static String rutaDe(long establecimientoId) {
		return "/api/establecimientos/" + establecimientoId + "/lotes";
	}

	@BeforeEach
	void dosUsuarios() throws Exception {
		ana = sesionDe(mvc, "ana@campo.com");
		beto = sesionDe(mvc, "beto@campo.com");
		campoDeAna = establecimiento("ana@campo.com", "La Juanita");
	}

	long establecimiento(String email, String nombre) {
		return jdbc.sql("INSERT INTO establecimiento (usuario_id, nombre) SELECT id, ? FROM usuario WHERE email = ? RETURNING id")
				.param(nombre).param(email).query(Long.class).single();
	}

	ResultActions enviar(MockHttpServletRequestBuilder pedido, MockHttpSession sesion, String nombre, String geometria)
			throws Exception {
		return mvc.perform(pedido.session(sesion).with(csrf()).contentType(MediaType.APPLICATION_JSON).content("""
				{"nombre": "%s", "geometria": %s}""".formatted(nombre, geometria)));
	}

	long crear(String nombre) throws Exception {
		String respuesta = enviar(post(rutaDe(campoDeAna)), ana, nombre, CUADRADO).andExpect(status().isCreated())
				.andReturn().getResponse().getContentAsString();
		return json.readTree(respuesta).get("id").asLong();
	}

	@Test
	void ca1_ca2_altaDelLoteRealConSuSuperficie() throws Exception {
		String geometria = json.readTree(Path.of("../data/lote-arroyo-cabral-01.geojson").toFile())
				.at("/features/0/geometry").toString();

		String respuesta = enviar(post(rutaDe(campoDeAna)), ana, " Lote 1 ", geometria).andExpect(status().isCreated())
				.andExpect(jsonPath("$.nombre").value("Lote 1"))
				.andExpect(jsonPath("$.establecimientoId").value(campoDeAna))
				.andExpect(jsonPath("$.superficieHa", closeTo(87.64, 0.1))) // la que midió Earth Engine
				.andReturn().getResponse().getContentAsString();

		// El polígono vuelve igual que como entró.
		assertThat(json.readTree(respuesta).get("geometria")).isEqualTo(json.readTree(geometria));
	}

	@Test
	void ca1_ca2_alEditarElPoligonoCambiaLaSuperficie() throws Exception {
		long id = crear("Lote 1");
		String mitad = anillo("[-63.41,-32.53],[-63.405,-32.53],[-63.405,-32.52],[-63.41,-32.52],[-63.41,-32.53]");
		double entera = jdbc.sql("SELECT superficie_ha FROM lote WHERE id = ?").param(id).query(Double.class).single();

		enviar(put("/api/lotes/" + id), ana, "Lote chico", mitad).andExpect(status().isOk());

		mvc.perform(get("/api/lotes/" + id).session(ana)).andExpect(status().isOk())
				.andExpect(jsonPath("$.nombre").value("Lote chico"))
				.andExpect(jsonPath("$.superficieHa", closeTo(entera / 2, 0.01)));
	}

	@Test
	void ca1_borraUnLote() throws Exception {
		long id = crear("Lote 1");

		mvc.perform(delete("/api/lotes/" + id).session(ana).with(csrf())).andExpect(status().isNoContent());

		mvc.perform(get("/api/lotes/" + id).session(ana)).andExpect(status().isNotFound());
	}

	@Test
	void listaSoloLosDelEstablecimientoOrdenadosPorNombre() throws Exception {
		crear("Lote 2");
		crear("Lote 1");
		long otro = establecimiento("ana@campo.com", "El Ombú");
		enviar(post(rutaDe(otro)), ana, "Lote 9", CUADRADO);

		mvc.perform(get(rutaDe(campoDeAna)).session(ana)).andExpect(status().isOk())
				.andExpect(jsonPath("$[*].nombre", contains("Lote 1", "Lote 2")));
	}

	@ParameterizedTest(name = "{0}")
	@CsvSource(delimiter = '|', textBlock = """
			lados que se cruzan | {"type":"Polygon","coordinates":[[[-63.41,-32.53],[-63.40,-32.52],[-63.40,-32.53],[-63.41,-32.52],[-63.41,-32.53]]]} | no es válido
			con un hueco | {"type":"Polygon","coordinates":[[[-63.41,-32.53],[-63.40,-32.53],[-63.40,-32.52],[-63.41,-32.53]],[[-63.404,-32.528],[-63.402,-32.528],[-63.402,-32.526],[-63.404,-32.528]]]} | huecos
			coordenadas invertidas | {"type":"Polygon","coordinates":[[[-32.53,-63.41],[-32.53,-63.40],[-32.52,-63.40],[-32.53,-63.41]]]} | fuera de Córdoba
			sin cerrar | {"type":"Polygon","coordinates":[[[-63.41,-32.53],[-63.40,-32.53],[-63.40,-32.52],[-63.41,-32.52]]]} | no está cerrado
			dos vértices | {"type":"Polygon","coordinates":[[[-63.41,-32.53],[-63.40,-32.53],[-63.41,-32.53]]]} | al menos 3 vértices
			punto con altura | {"type":"Polygon","coordinates":[[[-63.41,-32.53,1],[-63.40,-32.53,1],[-63.40,-32.52,1],[-63.41,-32.53,1]]]} | [longitud, latitud]
			otro tipo | {"type":"MultiPoint","coordinates":[]} | Se espera un polígono
			sin polígono | null | obligatorio
			""")
	void ca1_rechazaPoligonosQueNoSirven(String caso, String geometria, String mensaje) throws Exception {
		enviar(post(rutaDe(campoDeAna)), ana, "Lote 1", geometria).andExpect(status().isBadRequest())
				.andExpect(jsonPath("$.errores.geometria", containsString(mensaje)));
	}

	@Test
	void ca1_alEditarTambienSeControlaElPoligono() throws Exception {
		long id = crear("Lote 1");

		enviar(put("/api/lotes/" + id), ana, "Lote 1",
				anillo("[-63.41,-32.53],[-63.40,-32.52],[-63.40,-32.53],[-63.41,-32.52],[-63.41,-32.53]"))
				.andExpect(status().isBadRequest());
	}

	/** Con más decimales de los que entrega la API, como los que manda un mapa al dibujar. */
	static final String CON_DECIMALES = anillo("[-63.4123456789012,-32.53],[-63.40,-32.53],[-63.40,-32.52],[-63.4123456789012,-32.53]");

	long crearConSolicitud(String nombre) throws Exception {
		String respuesta = enviar(post(rutaDe(campoDeAna)), ana, nombre, CON_DECIMALES).andReturn().getResponse()
				.getContentAsString();
		long id = json.readTree(respuesta).get("id").asLong();
		jdbc.sql("INSERT INTO solicitud_analisis (lote_id, desde, hasta) VALUES (?, '2026-09-01', '2026-09-30')")
				.param(id).update();
		return id;
	}

	List<Long> lotesConSolicitudes() {
		return jdbc.sql("SELECT lote_id FROM solicitud_analisis ORDER BY lote_id").query(Long.class).list();
	}

	@Test
	void alCambiarElPoligonoSeBorranSoloLosAnalisisDeEseLote() throws Exception {
		long lote = crearConSolicitud("Lote 1");
		long otro = crearConSolicitud("Lote 2");

		enviar(put("/api/lotes/" + lote), ana, "Lote 1", CUADRADO).andExpect(status().isOk());

		assertThat(lotesConSolicitudes()).containsExactly(otro);
	}

	@Test
	void alCambiarSoloElNombreSeConservanLosAnalisis() throws Exception {
		long lote = crearConSolicitud("Lote 1");
		String recibido = json.readTree(mvc.perform(get("/api/lotes/" + lote).session(ana)).andReturn().getResponse()
				.getContentAsString()).get("geometria").toString();

		enviar(put("/api/lotes/" + lote), ana, "Lote Norte", recibido).andExpect(status().isOk());

		assertThat(lotesConSolicitudes()).containsExactly(lote);
	}

	@Test
	void otroUsuarioNoPuedeBorrarAnalisisCambiandoElPoligono() throws Exception {
		long lote = crearConSolicitud("Lote 1");

		enviar(put("/api/lotes/" + lote), beto, "Lote 1", CUADRADO).andExpect(status().isNotFound());

		assertThat(lotesConSolicitudes()).containsExactly(lote);
	}

	@Test
	void noSeRepiteElNombreEnElEstablecimiento() throws Exception {
		crear("Lote 1");

		enviar(post(rutaDe(campoDeAna)), ana, "Lote 1", CUADRADO).andExpect(status().isConflict())
				.andExpect(jsonPath("$.detail").value("Ya hay un lote con ese nombre en el establecimiento"));
	}

	@Test
	void nadieAccedeALosLotesDeOtro() throws Exception {
		long id = crear("Lote 1");

		mvc.perform(get(rutaDe(campoDeAna)).session(beto)).andExpect(status().isNotFound());
		enviar(post(rutaDe(campoDeAna)), beto, "Intruso", CUADRADO).andExpect(status().isNotFound());
		mvc.perform(get("/api/lotes/" + id).session(beto)).andExpect(status().isNotFound());
		enviar(put("/api/lotes/" + id), beto, "Robado", CUADRADO).andExpect(status().isNotFound());
		mvc.perform(delete("/api/lotes/" + id).session(beto).with(csrf())).andExpect(status().isNotFound());

		assertThat(jdbc.sql("SELECT nombre FROM lote").query(String.class).list()).containsExactly("Lote 1");
	}

}
