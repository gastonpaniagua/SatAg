package com.satag.backend.analisis;

import java.nio.file.Path;
import java.util.List;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.core.io.FileSystemResource;
import org.springframework.core.io.Resource;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.server.ResponseStatusException;

import com.satag.backend.usuario.UsuarioAutenticado;

@RestController
class AnalisisController {

	private final AnalisisRepository analisis;

	private final SolicitudRepository solicitudes;

	private final Path carpetaMapas;

	AnalisisController(AnalisisRepository analisis, SolicitudRepository solicitudes,
			@Value("${satag.carpeta-mapas}") String carpetaMapas) {
		this.analisis = analisis;
		this.solicitudes = solicitudes;
		// Como String: si se pide un Path, Spring lo busca dentro de la aplicación web y no en el disco.
		this.carpetaMapas = Path.of(carpetaMapas);
	}

	@GetMapping("/api/lotes/{loteId}/analisis")
	List<Analisis> listar(@PathVariable Long loteId, @AuthenticationPrincipal UsuarioAutenticado usuario) {
		if (!solicitudes.existeLote(loteId, usuario.getId())) {
			throw noExiste("No existe ese lote");
		}
		return analisis.listar(loteId, usuario.getId());
	}

	@GetMapping(path = "/api/analisis/{id}/zonas", produces = "application/geo+json")
	String zonas(@PathVariable Long id, @AuthenticationPrincipal UsuarioAutenticado usuario) {
		return analisis.zonas(id, usuario.getId()).orElseThrow(AnalisisController::sinResultado);
	}

	@GetMapping(path = "/api/analisis/{id}/mapa", produces = MediaType.IMAGE_PNG_VALUE)
	Resource mapa(@PathVariable Long id, @AuthenticationPrincipal UsuarioAutenticado usuario) {
		String archivo = analisis.archivoDelMapa(id, usuario.getId()).orElseThrow(AnalisisController::sinResultado);
		Resource mapa = new FileSystemResource(carpetaMapas.resolve(archivo));
		if (!mapa.exists()) {
			throw noExiste("No se encuentra el archivo del mapa");
		}
		return mapa;
	}

	private static ResponseStatusException sinResultado() {
		return noExiste("No existe un resultado para ese análisis");
	}

	private static ResponseStatusException noExiste(String detalle) {
		return new ResponseStatusException(HttpStatus.NOT_FOUND, detalle);
	}

}
