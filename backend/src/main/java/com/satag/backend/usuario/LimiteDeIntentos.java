package com.satag.backend.usuario;

import java.time.Clock;
import java.time.Duration;
import java.time.Instant;
import java.util.LinkedHashMap;
import java.util.Map;

import org.springframework.stereotype.Component;

/**
 * Frena a quien prueba contraseñas: 5 intentos fallidos con el mismo email desde la misma IP obligan a esperar 15
 * minutos. Contar también por IP evita que un tercero le bloquee la cuenta a su dueño. Vive en memoria: vale para una
 * sola instancia de la API y se borra al reiniciarla.
 */
@Component
public class LimiteDeIntentos {

	static final int MAXIMO = 5;

	static final Duration ESPERA = Duration.ofMinutes(15);

	/** Cuántas combinaciones se recuerdan: sin un tope, inventar emails agotaría la memoria. */
	static final int CAPACIDAD = 10_000;

	private static final int LARGO_MAXIMO_EMAIL = 254;

	private record Clave(String email, String ip) {
	}

	private record Intentos(int cantidad, Instant ultimo) {
	}

	/** Del que lleva más tiempo sin intentos al más reciente. */
	private final Map<Clave, Intentos> intentos = new LinkedHashMap<>();

	private final Clock reloj;

	public LimiteDeIntentos() {
		this(Clock.systemUTC());
	}

	LimiteDeIntentos(Clock reloj) {
		this.reloj = reloj;
	}

	/**
	 * Se llama antes de comprobar la contraseña: contar recién al fallar dejaría pasar muchos pedidos simultáneos.
	 * Los rechazados no se cuentan, así insistir no alarga la espera.
	 */
	public synchronized void anotar(String email, String ip) {
		Instant ahora = reloj.instant();
		intentos.values().removeIf(i -> !ahora.isBefore(i.ultimo().plus(ESPERA)));

		Clave clave = clave(email, ip);
		Intentos previos = intentos.getOrDefault(clave, new Intentos(0, ahora));
		if (previos.cantidad() >= MAXIMO) {
			throw new DemasiadosIntentosException(Duration.between(ahora, previos.ultimo().plus(ESPERA)));
		}
		intentos.remove(clave); // al volver a agregarlo queda último
		if (intentos.size() >= CAPACIDAD) {
			intentos.remove(intentos.keySet().iterator().next());
		}
		intentos.put(clave, new Intentos(previos.cantidad() + 1, ahora));
	}

	/** Al entrar bien, o si el error no fue de la persona, la cuenta vuelve a cero. */
	public synchronized void olvidar(String email, String ip) {
		intentos.remove(clave(email, ip));
	}

	private static Clave clave(String email, String ip) {
		String normalizado = email == null ? "" : Usuario.normalizarEmail(email);
		return new Clave(normalizado.substring(0, Math.min(normalizado.length(), LARGO_MAXIMO_EMAIL)), ip);
	}

}
