package com.satag.backend;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.within;

import java.nio.file.Files;
import java.nio.file.Path;

import org.flywaydb.core.Flyway;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.context.annotation.Import;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.jdbc.datasource.DriverManagerDataSource;
import org.testcontainers.postgresql.PostgreSQLContainer;

/** La aplicación arranca contra PostGIS real y las migraciones dejan la base lista para lo espacial. */
@Import(TestcontainersConfiguration.class)
@SpringBootTest
class BaseDeDatosTests {

	@Autowired
	JdbcClient jdbc;

	@Autowired
	PostgreSQLContainer postgres;

	@Test
	void lasMigracionesHabilitanPostgisEnUnaBaseVacia() {
		// La imagen ya trae PostGIS activado en su base inicial: para probar la migración hace falta una vacía.
		jdbc.sql("CREATE DATABASE vacia TEMPLATE template0").update();
		var vacia = new DriverManagerDataSource(
				postgres.getJdbcUrl().replace("/" + postgres.getDatabaseName(), "/vacia"),
				postgres.getUsername(), postgres.getPassword());

		Flyway.configure().dataSource(vacia).load().migrate();

		assertThat(JdbcClient.create(vacia).sql("SELECT count(*) FROM pg_extension WHERE extname = 'postgis'")
				.query(Integer.class).single()).isEqualTo(1);
	}

	@Test
	void alPasarElMapaALaBaseLoYaAnalizadoVuelveALaCola() {
		jdbc.sql("CREATE DATABASE anterior TEMPLATE template0").update();
		var anterior = new DriverManagerDataSource(
				postgres.getJdbcUrl().replace("/" + postgres.getDatabaseName(), "/anterior"),
				postgres.getUsername(), postgres.getPassword());
		Flyway.configure().dataSource(anterior).target("3").load().migrate();
		var base = JdbcClient.create(anterior);
		base.sql("""
				WITH u AS (INSERT INTO usuario (email, password_hash, nombre) VALUES ('ana@campo.com', 'h', 'Ana') RETURNING id),
				e AS (INSERT INTO establecimiento (usuario_id, nombre) SELECT id, 'Campo' FROM u RETURNING id),
				l AS (INSERT INTO lote (establecimiento_id, nombre, geom)
				    SELECT id, 'Lote', ST_MakeEnvelope(-63.41, -32.53, -63.40, -32.52, 4326) FROM e RETURNING id),
				s AS (INSERT INTO solicitud_analisis (lote_id, desde, hasta) SELECT id, '2026-09-01', '2026-09-30' FROM l
				    RETURNING id, lote_id)
				INSERT INTO analisis (solicitud_id, lote_id, fecha_imagen, estado, intentos, iniciado_en, terminado_en)
				SELECT id, lote_id, fecha, estado, 2, now(), now() FROM s,
				    (VALUES (date '2026-09-02', 'hecho'), (date '2026-09-10', 'sin_datos')) AS v (fecha, estado)
				""").update();
		base.sql("""
				INSERT INTO resultado_ndvi SELECT id, 'IMG', now(), 10, 10, 0.8, 0.1, 0.7, 0.8, 0.9, 'x.png',
				    ST_MakeEnvelope(-63.41, -32.53, -63.40, -32.52, 4326) FROM analisis WHERE estado = 'hecho'
				""").update();
		base.sql("""
				INSERT INTO zona_anomala (analisis_id, tipo, geom, superficie_ha, ndvi_media)
				SELECT analisis_id, 'baja', png_limites, 1, 0.5 FROM resultado_ndvi
				""").update();

		Flyway.configure().dataSource(anterior).load().migrate();

		assertThat(base.sql("""
				SELECT fecha_imagen || ' ' || estado || ' ' || intentos || ' ' || (terminado_en IS NULL)
				FROM analisis ORDER BY fecha_imagen""").query(String.class).list())
				.containsExactly("2026-09-02 pendiente 0 true", "2026-09-10 sin_datos 2 false");
		// Sin restos: si no, el worker chocaría al guardar el resultado nuevo o duplicaría las zonas.
		assertThat(base.sql("SELECT (SELECT count(*) FROM resultado_ndvi) + (SELECT count(*) FROM zona_anomala)")
				.query(Integer.class).single()).isZero();
	}

	@Test
	void laAplicacionAplicaLasMigracionesAlArrancar() {
		assertThat(jdbc.sql("SELECT success FROM flyway_schema_history WHERE version = '1'")
				.query(Boolean.class).single()).isTrue();
	}

	@Test
	void laSuperficieGeograficaDelLoteRealCoincideConEarthEngine() throws Exception {
		String geojson = Files.readString(Path.of("../data/lote-arroyo-cabral-01.geojson"));

		Double hectareas = jdbc.sql("""
				SELECT ST_Area(ST_GeomFromGeoJSON(CAST(:geojson AS jsonb) -> 'features' -> 0 -> 'geometry')::geography) / 10000
				""").param("geojson", geojson).query(Double.class).single();

		assertThat(hectareas).isCloseTo(87.64, within(0.1)); // la misma que midió Earth Engine (CP-HU01-01)
	}

}
