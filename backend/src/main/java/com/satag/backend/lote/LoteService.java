package com.satag.backend.lote;

import java.util.List;
import java.util.function.Supplier;

import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import com.satag.backend.comun.DatoInvalidoException;
import com.satag.backend.comun.Restricciones;
import com.satag.backend.establecimiento.EstablecimientoService;

import tools.jackson.databind.json.JsonMapper;

@Service
@Transactional
class LoteService {

	private final LoteRepository lotes;

	private final EstablecimientoService establecimientos;

	private final JsonMapper json;

	LoteService(LoteRepository lotes, EstablecimientoService establecimientos, JsonMapper json) {
		this.lotes = lotes;
		this.establecimientos = establecimientos;
		this.json = json;
	}

	@Transactional(readOnly = true)
	List<Lote> listar(Long establecimientoId, Long usuarioId) {
		establecimientos.buscar(establecimientoId, usuarioId); // 404 si no es suyo
		return lotes.listar(establecimientoId, usuarioId);
	}

	@Transactional(readOnly = true)
	Lote buscar(Long id, Long usuarioId) {
		return lotes.buscar(id, usuarioId).orElseThrow(LoteService::noExiste);
	}

	Lote crear(Long establecimientoId, LotePedido pedido, Long usuarioId) {
		establecimientos.buscar(establecimientoId, usuarioId); // 404 si no es suyo
		String geojson = geojson(pedido);
		return guardar(() -> lotes.crear(establecimientoId, pedido.nombre().strip(), geojson));
	}

	Lote editar(Long id, LotePedido pedido, Long usuarioId) {
		String geojson = geojson(pedido);
		lotes.borrarAnalisisSiCambiaElPoligono(id, geojson, usuarioId); // antes de perder el anterior
		return guardar(() -> lotes.editar(id, pedido.nombre().strip(), geojson, usuarioId)
				.orElseThrow(LoteService::noExiste));
	}

	void borrar(Long id, Long usuarioId) {
		if (!lotes.borrar(id, usuarioId)) {
			throw noExiste();
		}
	}

	private String geojson(LotePedido pedido) {
		pedido.geometria().validar();
		return json.writeValueAsString(pedido.geometria());
	}

	private static Lote guardar(Supplier<Lote> operacion) {
		try {
			return operacion.get();
		}
		catch (DataIntegrityViolationException error) {
			if (Restricciones.fallo(error, "lote_geom_valida")) {
				throw new DatoInvalidoException("geometria", "El polígono no es válido: sus lados se cruzan o se tocan");
			}
			if (Restricciones.fallo(error, "lote_nombre_unico")) {
				throw new ResponseStatusException(HttpStatus.CONFLICT, "Ya hay un lote con ese nombre en el establecimiento");
			}
			throw error;
		}
	}

	private static ResponseStatusException noExiste() {
		return new ResponseStatusException(HttpStatus.NOT_FOUND, "No existe ese lote");
	}

}
