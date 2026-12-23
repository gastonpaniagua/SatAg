package com.satag.backend;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.assertj.core.api.Assertions.within;

import java.nio.file.Files;
import java.nio.file.Path;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.context.annotation.Import;
import org.springframework.dao.DataAccessException;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.dao.DuplicateKeyException;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.transaction.annotation.Transactional;

/** Restricciones de usuario, establecimiento y lote en PostGIS real. Cada test se deshace al terminar. */
@Import(TestcontainersConfiguration.class)
@SpringBootTest
@Transactional
class EsquemaTests {

	static final String CUADRADO = "POLYGON((-63.41 -32.53, -63.40 -32.53, -63.40 -32.52, -63.41 -32.52, -63.41 -32.53))";

	@Autowired
	JdbcClient jdbc;

	long usuario(String email) {
		return jdbc.sql("INSERT INTO usuario (email, password_hash, nombre) VALUES (?, 'hash', 'Ana') RETURNING id")
				.param(email).query(Long.class).single();
	}

	long establecimiento(long usuarioId, String nombre) {
		return jdbc.sql("INSERT INTO establecimiento (usuario_id, nombre) VALUES (?, ?) RETURNING id")
				.param(usuarioId).param(nombre).query(Long.class).single();
	}

	long lote(long establecimientoId, String nombre, String wkt) {
		return jdbc.sql("INSERT INTO lote (establecimiento_id, nombre, geom) VALUES (?, ?, ST_GeomFromText(?, 4326)) RETURNING id")
				.param(establecimientoId).param(nombre).param(wkt).query(Long.class).single();
	}

	@Test
	void hu15_noHayDosUsuariosConElMismoEmail() {
		usuario("ana@campo.com");

		assertThatThrownBy(() -> usuario("ana@campo.com"))
				.isInstanceOf(DuplicateKeyException.class).hasMessageContaining("usuario_email_unico");
	}

	@Test
	void hu15_elEmailSeGuardaEnMinusculas() {
		assertThatThrownBy(() -> usuario("Ana@campo.com"))
				.isInstanceOf(DataIntegrityViolationException.class).hasMessageContaining("usuario_email_en_minusculas");
	}

	@Test
	void hu16_unUsuarioNoRepiteElNombreDeUnEstablecimiento() {
		long ana = usuario("ana@campo.com");
		establecimiento(ana, "La Juanita");

		assertThatThrownBy(() -> establecimiento(ana, "La Juanita"))
				.isInstanceOf(DuplicateKeyException.class).hasMessageContaining("establecimiento_nombre_unico");
	}

	@Test
	void hu16_dosUsuariosPuedenUsarElMismoNombre() {
		establecimiento(usuario("ana@campo.com"), "La Juanita");

		assertThat(establecimiento(usuario("beto@campo.com"), "La Juanita")).isPositive();
	}

	@Test
	void hu16_unEstablecimientoNecesitaUnUsuarioQueExista() {
		assertThatThrownBy(() -> establecimiento(-1, "La Juanita"))
				.isInstanceOf(DataIntegrityViolationException.class).hasMessageContaining("establecimiento_usuario_fk");
	}

	@Test
	void hu17_unEstablecimientoNoRepiteElNombreDeUnLote() {
		long campo = establecimiento(usuario("ana@campo.com"), "La Juanita");
		lote(campo, "Lote 1", CUADRADO);

		assertThatThrownBy(() -> lote(campo, "Lote 1", CUADRADO))
				.isInstanceOf(DuplicateKeyException.class).hasMessageContaining("lote_nombre_unico");
	}

	@Test
	void hu17_dosEstablecimientosPuedenUsarElMismoNombreDeLote() {
		long ana = usuario("ana@campo.com");
		lote(establecimiento(ana, "La Juanita"), "Lote 1", CUADRADO);

		assertThat(lote(establecimiento(ana, "El Ombú"), "Lote 1", CUADRADO)).isPositive();
	}

	@Test
	void hu17_unLoteNecesitaUnEstablecimientoQueExista() {
		assertThatThrownBy(() -> lote(-1, "Lote 1", CUADRADO))
				.isInstanceOf(DataIntegrityViolationException.class).hasMessageContaining("lote_establecimiento_fk");
	}

	@ParameterizedTest
	@ValueSource(strings = {
			"POLYGON((-63.41 -32.53, -63.40 -32.52, -63.40 -32.53, -63.41 -32.52, -63.41 -32.53))", // lados que se cruzan
			"POLYGON EMPTY" })
	void hu17_ca1_laBaseRechazaPoligonosInvalidos(String wkt) {
		long campo = establecimiento(usuario("ana@campo.com"), "La Juanita");

		assertThatThrownBy(() -> lote(campo, "Lote 1", wkt))
				.isInstanceOf(DataIntegrityViolationException.class).hasMessageContaining("lote_geom_valida");
	}

	@Test
	void hu17_ca1_soloAceptaPoligonos() {
		long campo = establecimiento(usuario("ana@campo.com"), "La Juanita");

		assertThatThrownBy(() -> lote(campo, "Lote 1", "POINT(-63.41 -32.53)"))
				.isInstanceOf(DataAccessException.class).hasMessageContaining("Geometry type (Point)");
	}

	@Test
	void hu17_ca2_laBaseCalculaLaSuperficieYLaActualizaConElPoligono() throws Exception {
		long campo = establecimiento(usuario("ana@campo.com"), "La Juanita");
		long lote = lote(campo, "Lote 1", CUADRADO);

		jdbc.sql("""
				UPDATE lote SET geom = ST_GeomFromGeoJSON(CAST(? AS jsonb) -> 'features' -> 0 -> 'geometry') WHERE id = ?
				""").param(Files.readString(Path.of("../data/lote-arroyo-cabral-01.geojson"))).param(lote).update();

		assertThat(jdbc.sql("SELECT superficie_ha FROM lote WHERE id = ?").param(lote).query(Double.class).single())
				.isCloseTo(87.64, within(0.1)); // la que midió Earth Engine
	}

}
