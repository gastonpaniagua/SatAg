package com.satag.backend.analisis;

import java.util.List;
import java.util.Optional;

import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Repository;

/** Todas las consultas filtran por el usuario dueño del establecimiento. */
@Repository
class SolicitudRepository {

	// Se cuenta por lote y fecha, no por solicitud: una imagen ya analizada por otro pedido no se repite.
	private static final String IMAGENES = "(SELECT count(*) FROM analisis a WHERE a.lote_id = s.lote_id "
			+ "AND a.fecha_imagen BETWEEN s.desde AND s.hasta";

	private static final String COLUMNAS = "s.id, s.lote_id, s.desde, s.hasta, s.estado, s.error_mensaje, s.creado_en, "
			+ IMAGENES + ") AS imagenes, "
			+ IMAGENES + " AND a.estado IN ('hecho', 'sin_datos', 'error')) AS imagenes_terminadas";

	private static final String LOTE_DEL_USUARIO = "lote l JOIN establecimiento e "
			+ "ON e.id = l.establecimiento_id AND e.usuario_id = :usuarioId";

	private final JdbcClient jdbc;

	SolicitudRepository(JdbcClient jdbc) {
		this.jdbc = jdbc;
	}

	/** Vacío si el lote no existe o es de otro usuario. */
	Optional<Solicitud> crear(Long loteId, SolicitudPedido pedido, Long usuarioId) {
		return jdbc.sql("INSERT INTO solicitud_analisis AS s (lote_id, desde, hasta) "
				+ "SELECT l.id, CAST(:desde AS date), CAST(:hasta AS date) FROM " + LOTE_DEL_USUARIO
				+ " WHERE l.id = :loteId RETURNING " + COLUMNAS)
				.param("loteId", loteId).param("desde", pedido.desde()).param("hasta", pedido.hasta())
				.param("usuarioId", usuarioId).query(Solicitud.class).optional();
	}

	boolean existeLote(Long loteId, Long usuarioId) {
		return jdbc.sql("SELECT EXISTS (SELECT 1 FROM " + LOTE_DEL_USUARIO + " WHERE l.id = :loteId)")
				.param("loteId", loteId).param("usuarioId", usuarioId).query(Boolean.class).single();
	}

	List<Solicitud> listar(Long loteId, Long usuarioId) {
		return jdbc.sql("SELECT " + COLUMNAS + " FROM solicitud_analisis s JOIN (" + LOTE_DEL_USUARIO
				+ ") ON l.id = s.lote_id WHERE s.lote_id = :loteId ORDER BY s.creado_en DESC, s.id DESC")
				.param("loteId", loteId).param("usuarioId", usuarioId).query(Solicitud.class).list();
	}

	Optional<Solicitud> buscar(Long id, Long usuarioId) {
		return jdbc.sql("SELECT " + COLUMNAS + " FROM solicitud_analisis s JOIN (" + LOTE_DEL_USUARIO
				+ ") ON l.id = s.lote_id WHERE s.id = :id")
				.param("id", id).param("usuarioId", usuarioId).query(Solicitud.class).optional();
	}

}
