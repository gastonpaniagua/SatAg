package com.satag.backend;

import java.time.ZoneOffset;
import java.util.TimeZone;

import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.boot.testcontainers.service.connection.ServiceConnection;
import org.springframework.context.annotation.Bean;
import org.testcontainers.postgresql.PostgreSQLContainer;
import org.testcontainers.utility.DockerImageName;

/** Base PostGIS real y descartable para los tests. Spring toma de acá la conexión. */
@TestConfiguration(proxyBeanMethods = false)
public class TestcontainersConfiguration {

	static {
		// Los tests no pasan por BackendApplication.main, que es donde la aplicación fija UTC.
		TimeZone.setDefault(TimeZone.getTimeZone(ZoneOffset.UTC));
	}

	static final DockerImageName IMAGEN_POSTGIS = DockerImageName.parse("postgis/postgis:17-3.7")
			.asCompatibleSubstituteFor("postgres");

	@Bean
	@ServiceConnection
	PostgreSQLContainer postgresContainer() {
		return new PostgreSQLContainer(IMAGEN_POSTGIS);
	}

}
