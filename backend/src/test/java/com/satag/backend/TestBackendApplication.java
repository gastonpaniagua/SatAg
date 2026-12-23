package com.satag.backend;

import org.springframework.boot.SpringApplication;

/** Arranca la API en desarrollo con una base PostGIS descartable: mvnw spring-boot:test-run */
public class TestBackendApplication {

	public static void main(String[] args) {
		SpringApplication.from(BackendApplication::main).with(TestcontainersConfiguration.class).run(args);
	}

}
