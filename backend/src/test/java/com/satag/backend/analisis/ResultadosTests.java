package com.satag.backend.analisis;

import static com.satag.backend.UsuariosDePrueba.sesionDe;
import static org.hamcrest.Matchers.contains;
import static org.hamcrest.Matchers.nullValue;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.content;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import java.nio.file.Files;
import java.nio.file.Path;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.context.annotation.Import;
import org.springframework.http.MediaType;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.mock.web.MockHttpSession;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.ResultActions;
import org.springframework.transaction.annotation.Transactional;

import com.satag.backend.TestcontainersConfiguration;

/** HU-19: ver lo que guardó el worker, contra PostGIS real. */
@Import(TestcontainersConfiguration.class)
@SpringBootTest
@AutoConfigureMockMvc
@Transactional
class ResultadosTests {

	static final byte[] PNG = { (byte) 0x89, 'P', 'N', 'G', 1, 2, 3 };

	@TempDir
	static Path mapas;

	@DynamicPropertySource
	static void carpetaDeMapas(DynamicPropertyRegistry propiedades) {
		propiedades.add("satag.carpeta-mapas", mapas::toString);
	}

	@Autowired
	MockMvc mvc;

	@Autowired
	JdbcClient jdbc;

	MockHttpSession ana;

	MockHttpSession beto;

	long lote;

	long hecho;

	long pendiente;

	@BeforeEach
	void unLoteConResultados() throws Exception {
		ana = sesionDe(mvc, "ana@campo.com");
		beto = sesionDe(mvc, "beto@campo.com");
		lote = crearLote();
		pendiente = analisis(lote, "2026-09-22", "pendiente");
		hecho = analisis(lote, "2026-09-02", "hecho");
		analisis(lote, "2026-09-10", "error");
		resultado(hecho);
		zona(hecho, "baja", "(-63.41 -32.53, -63.40 -32.53, -63.40 -32.52, -63.41 -32.53)", 0.9012, 0.4642);
		zona(hecho, "alta", "(-63.40 -32.53, -63.39 -32.53, -63.39 -32.52, -63.40 -32.53)", 0.2604, 0.9517);
	}

	long crearLote() {
		return jdbc.sql("""
				WITH campo AS (INSERT INTO establecimiento (usuario_id, nombre)
				    SELECT id, 'Campo ' || clock_timestamp() FROM usuario WHERE email = 'ana@campo.com' RETURNING id),
				nuevo AS (INSERT INTO lote (establecimiento_id, nombre, geom) SELECT id, 'Lote 1', ST_GeomFromText(
				    'POLYGON((-63.41 -32.53, -63.40 -32.53, -63.40 -32.52, -63.41 -32.52, -63.41 -32.53))', 4326)
				    FROM campo RETURNING id)
				INSERT INTO solicitud_analisis (lote_id, desde, hasta) SELECT id, '2026-09-01', '2026-09-30' FROM nuevo
				RETURNING lote_id
				""").query(Long.class).single();
	}

	long analisis(long lote, String fecha, String estado) {
		return jdbc.sql("""
				INSERT INTO analisis (solicitud_id, lote_id, fecha_imagen, estado, error_mensaje)
				SELECT id, lote_id, CAST(? AS date), ?, CASE WHEN ? = 'error' THEN 'falló' END
				FROM solicitud_analisis WHERE lote_id = ? RETURNING id
				""").params(fecha, estado, estado, lote).query(Long.class).single();
	}

	void resultado(long analisis) {
		jdbc.sql("""
				INSERT INTO resultado_ndvi VALUES (?, 'IMG_1', '2026-09-02 14:21:54+00', 8000, 7000,
				    0.8410, 0.0612, 0.7801, 0.8555, 0.8902, 'mapa.png', ST_MakeEnvelope(-63.42, -32.54, -63.39, -32.51, 4326))
				""").param(analisis).update();
	}

	void zona(long analisis, String tipo, String anillo, double hectareas, double ndvi) {
		jdbc.sql("INSERT INTO zona_anomala (analisis_id, tipo, geom, superficie_ha, ndvi_media) "
				+ "VALUES (?, ?, ST_GeomFromText(?, 4326), ?, ?)")
				.params(analisis, tipo, "POLYGON(" + anillo + ")", hectareas, ndvi).update();
	}

	ResultActions ver(MockHttpSession sesion, String ruta) throws Exception {
		return mvc.perform(get(ruta).session(sesion));
	}

	@Test
	void listaLosAnalisisDelLotePorFechaConSuResultado() throws Exception {
		long otroLote = crearLote();
		analisis(otroLote, "2026-09-15", "sin_datos");

		ver(ana, "/api/lotes/" + lote + "/analisis").andExpect(status().isOk())
				.andExpect(jsonPath("$[*].fecha", contains("2026-09-02", "2026-09-10", "2026-09-22")))
				.andExpect(jsonPath("$[*].estado", contains("hecho", "error", "pendiente")))
				.andExpect(jsonPath("$[0].id").value(hecho))
				.andExpect(jsonPath("$[1].errorMensaje").value("falló"))
				.andExpect(jsonPath("$[1].resultado").value(nullValue()))
				.andExpect(content().json("""
						[{"resultado": {"imagenId": "IMG_1", "adquiridaEn": "2026-09-02T14:21:54Z", "porcentajeValido": 87.5,
						  "ndviMedia": 0.841, "ndviDesvio": 0.0612, "ndviP10": 0.7801, "ndviP50": 0.8555, "ndviP90": 0.8902,
						  "zonas": 2, "limitesMapa": {"sur": -32.54, "oeste": -63.42, "norte": -32.51, "este": -63.39}}},
						 {}, {}]"""));
	}

	@Test
	void entregaLasZonasComoGeoJsonNumeradas() throws Exception {
		ver(ana, "/api/analisis/" + hecho + "/zonas").andExpect(status().isOk())
				.andExpect(content().contentTypeCompatibleWith("application/geo+json"))
				.andExpect(content().json("""
						{"type": "FeatureCollection", "features": [
						  {"type": "Feature",
						   "properties": {"numero": 1, "tipo": "baja", "superficieHa": 0.90, "ndviMedia": 0.464},
						   "geometry": {"type": "Polygon",
						     "coordinates": [[[-63.41, -32.53], [-63.4, -32.53], [-63.4, -32.52], [-63.41, -32.53]]]}},
						  {"type": "Feature",
						   "properties": {"numero": 2, "tipo": "alta", "superficieHa": 0.26, "ndviMedia": 0.952},
						   "geometry": {"type": "Polygon",
						     "coordinates": [[[-63.4, -32.53], [-63.39, -32.53], [-63.39, -32.52], [-63.4, -32.53]]]}}
						]}"""));
	}

	@Test
	void sinAnomaliasDevuelveUnaListaVacia() throws Exception {
		jdbc.sql("DELETE FROM zona_anomala").update();

		ver(ana, "/api/analisis/" + hecho + "/zonas").andExpect(status().isOk())
				.andExpect(content().json("""
						{"type": "FeatureCollection", "features": []}"""));
	}

	@Test
	void entregaElMapaPng() throws Exception {
		Files.write(mapas.resolve("mapa.png"), PNG);

		ver(ana, "/api/analisis/" + hecho + "/mapa").andExpect(status().isOk())
				.andExpect(content().contentType(MediaType.IMAGE_PNG)).andExpect(content().bytes(PNG));
	}

	@Test
	void siFaltaElArchivoDelMapaResponde404() throws Exception {
		jdbc.sql("UPDATE resultado_ndvi SET png_ruta = 'perdido.png'").update();

		mvc.perform(get("/api/analisis/" + hecho + "/mapa").session(ana).accept("image/*"))
				.andExpect(status().isNotFound());
	}

	@Test
	void sinResultadoNoHayZonasNiMapa() throws Exception {
		ver(ana, "/api/analisis/" + pendiente + "/zonas").andExpect(status().isNotFound())
				.andExpect(jsonPath("$.detail").value("No existe un resultado para ese análisis"));
		ver(ana, "/api/analisis/" + pendiente + "/mapa").andExpect(status().isNotFound());
	}

	@Test
	void nadieVeResultadosDeLotesDeOtro() throws Exception {
		Files.write(mapas.resolve("mapa.png"), PNG);

		ver(beto, "/api/lotes/" + lote + "/analisis").andExpect(status().isNotFound());
		ver(beto, "/api/analisis/" + hecho + "/zonas").andExpect(status().isNotFound());
		ver(beto, "/api/analisis/" + hecho + "/mapa").andExpect(status().isNotFound());
	}

}
