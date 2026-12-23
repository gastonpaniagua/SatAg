package com.satag.backend.analisis;

import static com.satag.backend.UsuariosDePrueba.sesionDe;
import static org.assertj.core.api.Assertions.assertThat;
import static org.hamcrest.Matchers.contains;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.csrf;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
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
import org.springframework.transaction.annotation.Transactional;

import com.satag.backend.TestcontainersConfiguration;

/** HU-18: pedir un análisis y seguir su avance, contra PostGIS real. */
@Import(TestcontainersConfiguration.class)
@SpringBootTest
@AutoConfigureMockMvc
@Transactional
class SolicitudesTests {

	@Autowired
	MockMvc mvc;

	@Autowired
	JdbcClient jdbc;

	MockHttpSession ana;

	MockHttpSession beto;

	long lote;

	@BeforeEach
	void unLoteDeAna() throws Exception {
		ana = sesionDe(mvc, "ana@campo.com");
		beto = sesionDe(mvc, "beto@campo.com");
		lote = jdbc.sql("""
				WITH campo AS (INSERT INTO establecimiento (usuario_id, nombre)
				    SELECT id, 'La Juanita' FROM usuario WHERE email = 'ana@campo.com' RETURNING id)
				INSERT INTO lote (establecimiento_id, nombre, geom) SELECT id, 'Lote 1', ST_GeomFromText(
				    'POLYGON((-63.41 -32.53, -63.40 -32.53, -63.40 -32.52, -63.41 -32.52, -63.41 -32.53))', 4326)
				FROM campo RETURNING id
				""").query(Long.class).single();
	}

	ResultActions pedir(MockHttpSession sesion, String cuerpo) throws Exception {
		return mvc.perform(post("/api/lotes/" + lote + "/solicitudes").session(sesion).with(csrf())
				.contentType(MediaType.APPLICATION_JSON).content(cuerpo));
	}

	long pedir(String desde, String hasta) throws Exception {
		pedir(ana, """
				{"desde": "%s", "hasta": "%s"}""".formatted(desde, hasta)).andExpect(status().isCreated());
		return jdbc.sql("SELECT max(id) FROM solicitud_analisis").query(Long.class).single();
	}

	void analisis(long solicitud, String fecha, String estado) {
		jdbc.sql("""
				INSERT INTO analisis (solicitud_id, lote_id, fecha_imagen, estado, error_mensaje)
				VALUES (?, ?, CAST(? AS date), ?, CASE WHEN ? = 'error' THEN 'falló' END)
				""").params(solicitud, lote, fecha, estado, estado).update();
	}

	@Test
	void ca1_elPedidoQuedaPendienteEnLaBase() throws Exception {
		pedir(ana, """
				{"desde": "2026-09-01", "hasta": "2026-09-30"}""").andExpect(status().isCreated())
				.andExpect(jsonPath("$.estado").value("pendiente")).andExpect(jsonPath("$.loteId").value(lote))
				.andExpect(jsonPath("$.desde").value("2026-09-01")).andExpect(jsonPath("$.hasta").value("2026-09-30"))
				.andExpect(jsonPath("$.creadoEn").isNotEmpty()).andExpect(jsonPath("$.imagenes").value(0));

		assertThat(jdbc.sql("SELECT estado FROM solicitud_analisis WHERE lote_id = ? AND desde = '2026-09-01' AND hasta = '2026-09-30'")
				.param(lote).query(String.class).single()).isEqualTo("pendiente");
	}

	@Test
	void ca1_muestraElAvanceConLasImagenesDelRango() throws Exception {
		long primera = pedir("2026-09-01", "2026-09-30");
		analisis(primera, "2026-09-01", "hecho"); // los dos extremos del rango cuentan
		analisis(primera, "2026-09-10", "sin_datos");
		analisis(primera, "2026-09-15", "error");
		analisis(primera, "2026-09-22", "en_proceso");
		analisis(primera, "2026-09-30", "pendiente");
		// El mismo rango en otro lote no se mezcla.
		jdbc.sql("""
				WITH otro AS (INSERT INTO lote (establecimiento_id, nombre, geom)
				    SELECT establecimiento_id, 'Lote 2', geom FROM lote WHERE id = ? RETURNING id),
				pedido AS (INSERT INTO solicitud_analisis (lote_id, desde, hasta)
				    SELECT id, '2026-09-01', '2026-09-30' FROM otro RETURNING id, lote_id)
				INSERT INTO analisis (solicitud_id, lote_id, fecha_imagen, estado) SELECT id, lote_id, '2026-09-12', 'hecho' FROM pedido
				""").param(lote).update();
		// Otro pedido sobre fechas ya analizadas: las informa aunque sean del primero.
		long segunda = pedir("2026-09-10", "2026-09-22");

		mvc.perform(get("/api/solicitudes/" + primera).session(ana)).andExpect(status().isOk())
				.andExpect(jsonPath("$.imagenes").value(5)).andExpect(jsonPath("$.imagenesTerminadas").value(3));
		mvc.perform(get("/api/solicitudes/" + segunda).session(ana))
				.andExpect(jsonPath("$.imagenes").value(3)).andExpect(jsonPath("$.imagenesTerminadas").value(2));
	}

	@Test
	void listaLasDelLoteDeLaMasNuevaALaMasVieja() throws Exception {
		long vieja = pedir("2026-09-01", "2026-09-30");
		long nueva = pedir("2026-10-01", "2026-10-31");

		mvc.perform(get("/api/lotes/" + lote + "/solicitudes").session(ana)).andExpect(status().isOk())
				.andExpect(jsonPath("$[*].id", contains((int) nueva, (int) vieja)));
	}

	@Test
	void informaElErrorDelRangoYDeLasFechasFaltantes() throws Exception {
		pedir(ana, """
				{"desde": "2026-09-01", "hasta": "2999-01-01"}""").andExpect(status().isBadRequest())
				.andExpect(jsonPath("$.errores.hasta").value("La fecha final no puede ser futura"));
		pedir(ana, "{}").andExpect(status().isBadRequest())
				.andExpect(jsonPath("$.errores.desde").isNotEmpty()).andExpect(jsonPath("$.errores.hasta").isNotEmpty());
	}

	@Test
	void nadiePideNiVeAnalisisDeLotesDeOtro() throws Exception {
		long solicitud = pedir("2026-09-01", "2026-09-30");

		pedir(beto, """
				{"desde": "2026-09-01", "hasta": "2026-09-30"}""").andExpect(status().isNotFound());
		mvc.perform(get("/api/lotes/" + lote + "/solicitudes").session(beto)).andExpect(status().isNotFound());
		mvc.perform(get("/api/solicitudes/" + solicitud).session(beto)).andExpect(status().isNotFound());

		assertThat(jdbc.sql("SELECT count(*) FROM solicitud_analisis").query(Integer.class).single()).isEqualTo(1);
	}

}
