package com.satag.backend.establecimiento;

import java.util.List;

import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import com.satag.backend.comun.Restricciones;

@Service
@Transactional
public class EstablecimientoService {

	private final EstablecimientoRepository establecimientos;

	EstablecimientoService(EstablecimientoRepository establecimientos) {
		this.establecimientos = establecimientos;
	}

	@Transactional(readOnly = true)
	List<Establecimiento> listar(Long usuarioId) {
		return establecimientos.findByUsuarioIdOrderByNombre(usuarioId);
	}

	/** Si es de otro usuario responde lo mismo que si no existe: no revela qué ids están en uso. */
	@Transactional(readOnly = true)
	public Establecimiento buscar(Long id, Long usuarioId) {
		return establecimientos.findByIdAndUsuarioId(id, usuarioId)
				.orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND, "No existe ese establecimiento"));
	}

	Establecimiento crear(EstablecimientoPedido pedido, Long usuarioId) {
		return guardar(new Establecimiento(usuarioId, pedido.nombre(), pedido.localidad()));
	}

	Establecimiento editar(Long id, EstablecimientoPedido pedido, Long usuarioId) {
		Establecimiento establecimiento = buscar(id, usuarioId);
		establecimiento.cambiarDatos(pedido.nombre(), pedido.localidad());
		return guardar(establecimiento);
	}

	void borrar(Long id, Long usuarioId) {
		establecimientos.delete(buscar(id, usuarioId));
		try {
			establecimientos.flush();
		}
		catch (DataIntegrityViolationException error) {
			if (Restricciones.fallo(error, "lote_establecimiento_fk")) {
				throw new ResponseStatusException(HttpStatus.CONFLICT,
						"El establecimiento tiene lotes: primero hay que borrarlos");
			}
			throw error;
		}
	}

	private Establecimiento guardar(Establecimiento establecimiento) {
		try {
			Establecimiento guardado = establecimientos.save(establecimiento);
			establecimientos.flush(); // para enterarse acá si la base lo rechaza
			return guardado;
		}
		catch (DataIntegrityViolationException error) {
			if (Restricciones.fallo(error, "establecimiento_nombre_unico")) {
				throw new ResponseStatusException(HttpStatus.CONFLICT, "Ya tenés un establecimiento con ese nombre");
			}
			throw error;
		}
	}

}
