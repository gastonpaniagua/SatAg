package com.satag.backend.usuario;

import static org.assertj.core.api.Assertions.assertThat;

import java.io.IOException;
import java.net.CookieManager;
import java.net.HttpCookie;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpRequest.BodyPublishers;
import java.net.http.HttpResponse;
import java.net.http.HttpResponse.BodyHandlers;

import org.junit.jupiter.api.Test;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.context.SpringBootTest.WebEnvironment;
import org.springframework.boot.test.web.server.LocalServerPort;
import org.springframework.context.annotation.Import;

import com.satag.backend.TestcontainersConfiguration;

/** HU-15 con servidor y cookies reales: lo que MockMvc no muestra (atributos de las cookies, token CSRF y /error). */
@Import(TestcontainersConfiguration.class)
@SpringBootTest(webEnvironment = WebEnvironment.RANDOM_PORT)
class SesionPorHttpTests {

	@LocalServerPort
	int puerto;

	final CookieManager cookies = new CookieManager();

	final HttpClient navegador = HttpClient.newBuilder().cookieHandler(cookies).build();

	HttpResponse<String> pedir(String metodo, String ruta, String tipo, String cuerpo, boolean conToken)
			throws IOException, InterruptedException {
		var pedido = HttpRequest.newBuilder(URI.create("http://localhost:" + puerto + ruta))
				.method(metodo, BodyPublishers.ofString(cuerpo)).header("Content-Type", tipo);
		if (conToken) {
			pedido.header("X-XSRF-TOKEN", valorDeCookie("XSRF-TOKEN"));
		}
		return navegador.send(pedido.build(), BodyHandlers.ofString());
	}

	HttpResponse<String> quienSoy() throws IOException, InterruptedException {
		return pedir("GET", "/api/sesion", "application/json", "", false);
	}

	String valorDeCookie(String nombre) {
		return cookies.getCookieStore().getCookies().stream().filter(c -> c.getName().equals(nombre))
				.map(HttpCookie::getValue).findFirst().orElseThrow();
	}

	@Test
	void ca1_registroEntradaYSalidaComoLosHaceUnNavegador() throws Exception {
		String json = "application/json";
		String formulario = "application/x-www-form-urlencoded";
		String cuenta = """
				{"email": "ana@campo.com", "password": "clave-de-prueba", "nombre": "Ana"}""";

		// Sin sesión: 401, pero ya entrega el token para poder registrarse y entrar.
		assertThat(quienSoy().statusCode()).isEqualTo(401);
		// Sin el token se rechaza con 403, y el paso por /error no lo convierte en 401.
		assertThat(pedir("POST", "/api/usuarios", json, cuenta, false).statusCode()).isEqualTo(403);
		assertThat(pedir("POST", "/api/usuarios", json, cuenta, true).statusCode()).isEqualTo(201);

		var entrada = pedir("POST", "/api/sesion", formulario, "email=ana%40campo.com&password=clave-de-prueba", true);
		assertThat(entrada.statusCode()).isEqualTo(204);
		assertThat(entrada.headers().allValues("Set-Cookie")).filteredOn(c -> c.startsWith("JSESSIONID="))
				.singleElement().asString().contains("HttpOnly", "SameSite=Lax");
		assertThat(quienSoy().body()).contains("ana@campo.com");
		String sesionAnterior = valorDeCookie("JSESSIONID");

		assertThat(pedir("DELETE", "/api/sesion", json, "", true).statusCode()).isEqualTo(204);

		// La sesión se corta en el servidor: una copia de la cookie ya no sirve.
		var conCookieVieja = HttpRequest.newBuilder(URI.create("http://localhost:" + puerto + "/api/sesion"))
				.header("Cookie", "JSESSIONID=" + sesionAnterior).build();
		assertThat(HttpClient.newHttpClient().send(conCookieVieja, BodyHandlers.ofString()).statusCode()).isEqualTo(401);
	}

}
