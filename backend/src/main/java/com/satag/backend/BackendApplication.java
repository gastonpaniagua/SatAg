package com.satag.backend;

import java.time.ZoneOffset;
import java.util.TimeZone;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

@SpringBootApplication
public class BackendApplication {

	public static void main(String[] args) {
		// Todo el sistema trabaja en UTC. Además, el driver le pasa a PostgreSQL la zona de Java, y en Windows
		// es "America/Buenos_Aires": un nombre viejo que la imagen de PostGIS rechaza al conectar.
		TimeZone.setDefault(TimeZone.getTimeZone(ZoneOffset.UTC));
		SpringApplication.run(BackendApplication.class, args);
	}

}
