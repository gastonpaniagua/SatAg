package com.satag.backend.usuario;

import static org.assertj.core.api.Assertions.assertThat;

import java.io.IOException;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpRequest.BodyPublishers;
import java.net.http.HttpResponse.BodyHandlers;

import org.junit.jupiter.api.Test;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.context.SpringBootTest.WebEnvironment;
import org.springframework.boot.test.web.server.LocalServerPort;
import org.springframework.context.annotation.Import;
import org.springframework.test.context.ActiveProfiles;

import com.satag.backend.TestcontainersConfiguration;

/** El límite de intentos con la configuración de la demo y los encabezados que manda Render, medidos en el servidor. */
@Import(TestcontainersConfiguration.class)
@ActiveProfiles("render")
@SpringBootTest(webEnvironment = WebEnvironment.RANDOM_PORT)
class LimiteEnRenderTests {

	/** Los intermediarios cambian de un pedido a otro. */
	private static final String[] CLOUDFLARE = { "104.23.213.71", "172.69.13.140", "108.162.245.44", "104.22.160.131",
			"172.71.150.10", "104.22.72.12" };

	@LocalServerPort
	int puerto;

	int entrar(String email, String ips) throws IOException, InterruptedException {
		var pedido = HttpRequest.newBuilder(URI.create("http://localhost:" + puerto + "/api/sesion"))
				.POST(BodyPublishers.ofString("email=" + email + "&password=incorrecta"))
				.header("Content-Type", "application/x-www-form-urlencoded")
				.header("Cookie", "XSRF-TOKEN=token").header("X-XSRF-TOKEN", "token")
				.header("X-Forwarded-For", ips).header("X-Forwarded-Proto", "https").build();
		return HttpClient.newHttpClient().send(pedido, BodyHandlers.ofString()).statusCode();
	}

	static String porLaPagina(String visitante, int pedido) {
		String borde = CLOUDFLARE[pedido % 6];
		return visitante + ", " + borde + ", " + borde + ",74.220.48.24, " + CLOUDFLARE[(pedido + 1) % 6] + ", 10.27.193.183";
	}

	static String directoALaApi(String visitante, int pedido) {
		return visitante + ", " + CLOUDFLARE[pedido % 6] + ", 10.31.209.27";
	}

	@Test
	void porLaPaginaFrenaAlVisitanteAunqueCambienLosIntermediarios() throws Exception {
		for (int i = 0; i < 5; i++) {
			assertThat(entrar("pagina@campo.com", porLaPagina("203.0.113.20", i))).isEqualTo(401);
		}

		assertThat(entrar("pagina@campo.com", porLaPagina("203.0.113.20", 5))).isEqualTo(429);
		// Ir directo a la API no da más intentos, y otra persona no queda bloqueada.
		assertThat(entrar("pagina@campo.com", directoALaApi("203.0.113.20", 0))).isEqualTo(429);
		assertThat(entrar("pagina@campo.com", porLaPagina("203.0.113.21", 5))).isEqualTo(401);
	}

	@Test
	void inventarUnaIpNoSalteaElLimite() throws Exception {
		for (int i = 0; i < 5; i++) {
			assertThat(entrar("directo@campo.com", directoALaApi("198.51.100." + i + ",203.0.113.22", i))).isEqualTo(401);
		}

		assertThat(entrar("directo@campo.com", directoALaApi("198.51.100.9,203.0.113.22", 5))).isEqualTo(429);
		assertThat(entrar("directo@campo.com", porLaPagina("198.51.100.9,203.0.113.22", 5))).isEqualTo(429);
	}

}
