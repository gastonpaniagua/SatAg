package com.satag.backend;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import java.util.List;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;
import org.junit.jupiter.params.provider.ValueSource;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.context.annotation.Import;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.transaction.annotation.Transactional;

/** Restricciones de las tablas que comparten la API y el worker, en PostGIS real. */
@Import(TestcontainersConfiguration.class)
@SpringBootTest
@Transactional
class EsquemaAnalisisTests {

	static final String CUADRADO = "POLYGON((-63.41 -32.53, -63.40 -32.53, -63.40 -32.52, -63.41 -32.52, -63.41 -32.53))";

	static final String CRUZADO = "POLYGON((-63.41 -32.53, -63.40 -32.52, -63.40 -32.53, -63.41 -32.52, -63.41 -32.53))";

	@Autowired
	JdbcClient jdbc;

	long lote;

	long solicitud;

	@BeforeEach
	void unaSolicitud() {
		long usuario = insertar("INSERT INTO usuario (email, password_hash, nombre) VALUES ('ana@campo.com', 'hash', 'Ana')");
		long campo = insertar("INSERT INTO establecimiento (usuario_id, nombre) VALUES (?, 'La Juanita')", usuario);
		lote = insertar("INSERT INTO lote (establecimiento_id, nombre, geom) VALUES (?, 'Lote 1', ST_GeomFromText(?, 4326))",
				campo, CUADRADO);
		solicitud = solicitud(lote);
	}

	long insertar(String sql, Object... valores) {
		return jdbc.sql(sql + " RETURNING id").params(valores).query(Long.class).single();
	}

	long solicitud(long loteId) {
		return insertar("INSERT INTO solicitud_analisis (lote_id, desde, hasta) VALUES (?, '2026-09-01', '2026-09-30')", loteId);
	}

	long analisis(long solicitudId, long loteId) {
		return insertar("INSERT INTO analisis (solicitud_id, lote_id, fecha_imagen) VALUES (?, ?, '2026-09-02')",
				solicitudId, loteId);
	}

	void resultado(long analisisId, int total, int validos) {
		jdbc.sql("""
				INSERT INTO resultado_ndvi (analisis_id, imagen_id, adquirida_en, pixeles_total, pixeles_validos, ndvi_media,
				    ndvi_desvio, ndvi_p10, ndvi_p50, ndvi_p90, png, png_limites)
				VALUES (?, 'IMG', '2026-09-02T14:21:54Z', ?, ?, 0.841, 0.05, 0.8, 0.85, 0.88, '\\x89504e47', ST_GeomFromText(?, 4326))
				""").params(analisisId, total, validos, CUADRADO).update();
	}

	void zona(long analisisId, String tipo, String wkt) {
		insertar("INSERT INTO zona_anomala (analisis_id, tipo, geom, superficie_ha, ndvi_media) "
				+ "VALUES (?, ?, ST_GeomFromText(?, 4326), 0.5, 0.4)", analisisId, tipo, wkt);
	}

	void rechaza(String restriccion, Runnable operacion) {
		assertThatThrownBy(operacion::run).isInstanceOf(DataIntegrityViolationException.class)
				.hasMessageContaining('"' + restriccion + '"');
	}

	@ParameterizedTest
	@ValueSource(strings = { "solicitud_analisis", "analisis" })
	void losTrabajosNacenPendientesYSinIntentos(String tabla) {
		analisis(solicitud, lote);

		var fila = jdbc.sql("SELECT estado, intentos FROM " + tabla).query().singleRow();

		assertThat(fila).containsEntry("estado", "pendiente").containsEntry("intentos", 0);
	}

	@Test
	void hu18_elRangoNoPuedeEstarInvertido() {
		rechaza("solicitud_rango_valido", () -> insertar(
				"INSERT INTO solicitud_analisis (lote_id, desde, hasta) VALUES (?, '2026-09-30', '2026-09-01')", lote));
	}

	@ParameterizedTest
	@CsvSource({ "solicitud_analisis, solicitud_estado_valido", "analisis, analisis_estado_valido" })
	void soloExistenLosEstadosDocumentados(String tabla, String restriccion) {
		analisis(solicitud, lote);

		rechaza(restriccion, () -> jdbc.sql("UPDATE " + tabla + " SET estado = 'inventado'").update());
	}

	@ParameterizedTest
	@CsvSource({
			"solicitud_analisis, 'error', , solicitud_mensaje_solo_en_error",
			"solicitud_analisis, 'pendiente', 'falló', solicitud_mensaje_solo_en_error",
			"analisis, 'error', , analisis_mensaje_solo_en_error",
			"analisis, 'pendiente', 'falló', analisis_mensaje_solo_en_error" })
	void hayMensajeDeErrorSoloEnEstadoError(String tabla, String estado, String mensaje, String restriccion) {
		analisis(solicitud, lote);

		rechaza(restriccion, () -> jdbc.sql("UPDATE " + tabla + " SET estado = ?, error_mensaje = CAST(? AS text)")
				.param(estado).param(mensaje).update());
	}

	@Test
	void hu19_unLoteTieneUnSoloAnalisisPorFecha() {
		analisis(solicitud, lote);
		long otraSolicitud = solicitud(lote);

		rechaza("analisis_lote_y_fecha_unicos", () -> analisis(otraSolicitud, lote));
	}

	@Test
	void hu19_elAnalisisEsDelMismoLoteQueSuSolicitud() {
		long otroLote = insertar("INSERT INTO lote (establecimiento_id, nombre, geom) "
				+ "SELECT establecimiento_id, 'Lote 2', geom FROM lote WHERE id = ?", lote);

		rechaza("analisis_solicitud_fk", () -> analisis(solicitud, otroLote));
	}

	@ParameterizedTest
	@CsvSource({ "100, 101", "100, 0" })
	void hu19_losPixelesValidosSonParteDelTotal(int total, int validos) {
		long analisis = analisis(solicitud, lote);

		rechaza("resultado_pixeles_validos", () -> resultado(analisis, total, validos));
	}

	@Test
	void hu19_laZonaEsBajaOAlta() {
		long analisis = analisis(solicitud, lote);

		rechaza("zona_tipo_valido", () -> zona(analisis, "media", CUADRADO));
	}

	@ParameterizedTest
	@ValueSource(strings = { CRUZADO, "POLYGON EMPTY" })
	void hu19_laZonaTieneUnPoligonoValido(String wkt) {
		long analisis = analisis(solicitud, lote);

		rechaza("zona_geom_valida", () -> zona(analisis, "baja", wkt));
	}

	@Test
	void alBorrarElLoteSeBorranSusAnalisis() {
		long analisis = analisis(solicitud, lote);
		resultado(analisis, 100, 80);
		zona(analisis, "baja", CUADRADO);

		jdbc.sql("DELETE FROM lote WHERE id = ?").param(lote).update();

		for (String tabla : List.of("solicitud_analisis", "analisis", "resultado_ndvi", "zona_anomala")) {
			assertThat(jdbc.sql("SELECT count(*) FROM " + tabla).query(Integer.class).single()).as(tabla).isZero();
		}
	}

}
