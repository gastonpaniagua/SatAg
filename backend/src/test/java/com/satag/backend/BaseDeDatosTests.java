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
