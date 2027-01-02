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

/** HU-15 y HU-27 con servidor y cookies reales: lo que MockMvc no muestra (atributos de las cookies, token CSRF y /error). */
@Import(TestcontainersConfiguration.class)
@SpringBootTest(webEnvironment = WebEnvironment.RANDOM_PORT, properties = "satag.demo.email=demo@campo.com")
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

	@Test
	void alEntrarEnLaDemoCambianLaSesionYElTokenCsrf() throws Exception {
		String json = "application/json";
		quienSoy();
		for (String email : new String[] { "demo@campo.com", "antes@campo.com" }) {
			pedir("POST", "/api/usuarios", json, """
					{"email": "%s", "password": "clave-de-prueba", "nombre": "Ana"}""".formatted(email), true);
		}
		pedir("POST", "/api/sesion", "application/x-www-form-urlencoded",
				"email=antes%40campo.com&password=clave-de-prueba", true);
		quienSoy();
		String sesionAnterior = valorDeCookie("JSESSIONID");
		String tokenAnterior = valorDeCookie("XSRF-TOKEN");

		assertThat(pedir("POST", "/api/sesion/demo", json, "", true).statusCode()).isEqualTo(204);

		assertThat(quienSoy().body()).contains("demo@campo.com");
		assertThat(valorDeCookie("JSESSIONID")).isNotEqualTo(sesionAnterior);
		assertThat(valorDeCookie("XSRF-TOKEN")).isNotEqualTo(tokenAnterior);
		// El token nuevo sirve para el pedido siguiente.
		assertThat(pedir("DELETE", "/api/sesion", json, "", true).statusCode()).isEqualTo(204);
	}

	/** Como llega un pedido que pasó por un servidor intermedio, que avisa la IP y el protocolo del visitante. */
	HttpResponse<String> pedirPorProxy(String ruta, String tipo, String cuerpo, String ip, String protocolo)
			throws IOException, InterruptedException {
		var pedido = HttpRequest.newBuilder(URI.create("http://localhost:" + puerto + ruta))
				.POST(BodyPublishers.ofString(cuerpo)).header("Content-Type", tipo)
				.header("Cookie", "XSRF-TOKEN=token").header("X-XSRF-TOKEN", "token")
				.header("X-Forwarded-For", ip).header("X-Forwarded-Proto", protocolo).build();
		return HttpClient.newHttpClient().send(pedido, BodyHandlers.ofString());
	}

	@Test
	void conHttpsLasCookiesViajanSoloCifradas() throws Exception {
		pedirPorProxy("/api/usuarios", "application/json", """
				{"email": "https@campo.com", "password": "clave-de-prueba", "nombre": "Ana"}""", "203.0.113.10", "https");
		String formulario = "email=https%40campo.com&password=clave-de-prueba";
		String tipo = "application/x-www-form-urlencoded";

		var conHttps = pedirPorProxy("/api/sesion", tipo, formulario, "203.0.113.10", "https");
		assertThat(conHttps.statusCode()).isEqualTo(204);
		assertThat(conHttps.headers().allValues("Set-Cookie")).anyMatch(c -> c.startsWith("JSESSIONID="))
				.allMatch(c -> c.contains("Secure"));

		// En desarrollo, sin HTTPS, tienen que seguir funcionando.
		var sinHttps = pedirPorProxy("/api/sesion", tipo, formulario, "203.0.113.10", "http");
		assertThat(sinHttps.headers().allValues("Set-Cookie")).anyMatch(c -> c.startsWith("JSESSIONID="))
				.noneMatch(c -> c.contains("Secure"));
	}

	@Test
	void elLimiteDistingueLaIpDelVisitanteYNoLaDelServidorIntermedio() throws Exception {
		String formulario = "email=limite%40campo.com&password=incorrecta";
		String tipo = "application/x-www-form-urlencoded";
		for (int i = 0; i < 5; i++) {
			assertThat(pedirPorProxy("/api/sesion", tipo, formulario, "203.0.113.11", "https").statusCode()).isEqualTo(401);
		}

		assertThat(pedirPorProxy("/api/sesion", tipo, formulario, "203.0.113.11", "https").statusCode()).isEqualTo(429);
		// Vale la última IP, la que agregó el servidor intermedio: inventar la anterior no saltea el límite.
		assertThat(pedirPorProxy("/api/sesion", tipo, formulario, "198.51.100.1, 203.0.113.11", "https").statusCode())
				.isEqualTo(429);
		assertThat(pedirPorProxy("/api/sesion", tipo, formulario, "203.0.113.12", "https").statusCode()).isEqualTo(401);
	}

}
