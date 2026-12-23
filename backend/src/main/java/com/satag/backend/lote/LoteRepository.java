package com.satag.backend.lote;

import java.util.List;
import java.util.Optional;

import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Repository;

/**
 * SQL directo: PostGIS convierte de GeoJSON a geometría y al revés, y calcula la superficie.
 * Todas las consultas llegan al lote a través de su establecimiento, para filtrar por el usuario dueño.
 */
@Repository
class LoteRepository {

	private static final String COLUMNAS = "l.id, l.establecimiento_id, l.nombre, ST_AsGeoJSON(l.geom) AS geometria, l.superficie_ha";

	private static final String DEL_USUARIO = "e.id = l.establecimiento_id AND e.usuario_id = :usuarioId";

	private static final String GEOMETRIA = "ST_GeomFromGeoJSON(CAST(:geojson AS text))";

	private final JdbcClient jdbc;

	LoteRepository(JdbcClient jdbc) {
		this.jdbc = jdbc;
	}

	List<Lote> listar(Long establecimientoId, Long usuarioId) {
		return jdbc.sql("SELECT " + COLUMNAS + " FROM lote l JOIN establecimiento e ON " + DEL_USUARIO
				+ " WHERE l.establecimiento_id = :establecimientoId ORDER BY l.nombre")
				.param("establecimientoId", establecimientoId).param("usuarioId", usuarioId).query(Lote.class).list();
	}

	Optional<Lote> buscar(Long id, Long usuarioId) {
		return jdbc.sql("SELECT " + COLUMNAS + " FROM lote l JOIN establecimiento e ON " + DEL_USUARIO + " WHERE l.id = :id")
				.param("id", id).param("usuarioId", usuarioId).query(Lote.class).optional();
	}

	/** Quien la llama ya comprobó que el establecimiento es del usuario. */
	Lote crear(Long establecimientoId, String nombre, String geojson) {
		return jdbc.sql("INSERT INTO lote AS l (establecimiento_id, nombre, geom) VALUES (:establecimientoId, :nombre, "
				+ GEOMETRIA + ") RETURNING " + COLUMNAS)
				.param("establecimientoId", establecimientoId).param("nombre", nombre).param("geojson", geojson)
				.query(Lote.class).single();
	}

	Optional<Lote> editar(Long id, String nombre, String geojson, Long usuarioId) {
		return jdbc.sql("UPDATE lote l SET nombre = :nombre, geom = " + GEOMETRIA + " FROM establecimiento e WHERE "
				+ DEL_USUARIO + " AND l.id = :id RETURNING " + COLUMNAS)
				.param("id", id).param("nombre", nombre).param("geojson", geojson).param("usuarioId", usuarioId)
				.query(Lote.class).optional();
	}

	/**
	 * Los análisis hechos con el polígono anterior ya no corresponden al lote. Se compara como GeoJSON, con los
	 * decimales que entrega la API: así, cambiar solo el nombre y devolver el mismo polígono no borra nada.
	 */
	void borrarAnalisisSiCambiaElPoligono(Long id, String geojson, Long usuarioId) {
		jdbc.sql("DELETE FROM solicitud_analisis s USING lote l, establecimiento e WHERE s.lote_id = l.id AND "
				+ DEL_USUARIO + " AND l.id = :id AND ST_AsGeoJSON(l.geom) <> ST_AsGeoJSON(" + GEOMETRIA + ")")
				.param("id", id).param("geojson", geojson).param("usuarioId", usuarioId).update();
	}

	/** Devuelve si había un lote de ese usuario para borrar. */
	boolean borrar(Long id, Long usuarioId) {
		return jdbc.sql("DELETE FROM lote l USING establecimiento e WHERE " + DEL_USUARIO + " AND l.id = :id")
				.param("id", id).param("usuarioId", usuarioId).update() == 1;
	}

}
