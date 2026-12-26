package com.satag.backend.analisis;

import java.sql.ResultSet;
import java.sql.SQLException;
import java.time.LocalDate;
import java.time.OffsetDateTime;
import java.util.List;
import java.util.Optional;

import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Repository;

/** Lee lo que guarda el worker. Todas las consultas filtran por el usuario dueño del establecimiento. */
@Repository
class AnalisisRepository {

	private static final String DEL_USUARIO = "analisis a JOIN (" + SolicitudRepository.LOTE_DEL_USUARIO
			+ ") ON l.id = a.lote_id";

	private final JdbcClient jdbc;

	AnalisisRepository(JdbcClient jdbc) {
		this.jdbc = jdbc;
	}

	/** Por fecha, para mostrarlos como serie temporal. Sin r.*: traería la imagen de cada mapa. */
	List<Analisis> listar(Long loteId, Long usuarioId) {
		return jdbc.sql("""
				SELECT a.id, a.fecha_imagen, a.estado, a.error_mensaje, r.imagen_id, r.adquirida_en,
				    r.ndvi_media, r.ndvi_desvio, r.ndvi_p10, r.ndvi_p50, r.ndvi_p90,
				    round(100.0 * r.pixeles_validos / r.pixeles_total, 1) AS porcentaje_valido,
				    ST_YMin(r.png_limites) AS sur, ST_XMin(r.png_limites) AS oeste,
				    ST_YMax(r.png_limites) AS norte, ST_XMax(r.png_limites) AS este,
				    (SELECT count(*) FROM zona_anomala z WHERE z.analisis_id = a.id) AS zonas
				FROM\s""" + DEL_USUARIO + """
				 LEFT JOIN resultado_ndvi r ON r.analisis_id = a.id
				WHERE a.lote_id = :loteId ORDER BY a.fecha_imagen
				""").param("loteId", loteId).param("usuarioId", usuarioId)
				.query((fila, numero) -> analisis(fila)).list();
	}

	/**
	 * Zonas como FeatureCollection, numeradas en el orden en que las guardó el worker. Vacío si el análisis no tiene
	 * resultado: una lista sin zonas querría decir que no se encontraron anomalías.
	 */
	Optional<String> zonas(Long id, Long usuarioId) {
		return jdbc.sql("""
				SELECT json_build_object('type', 'FeatureCollection', 'features', (
				    SELECT coalesce(json_agg(json_build_object(
				        'type', 'Feature',
				        'properties', json_build_object('numero', z.numero, 'tipo', z.tipo,
				            'superficieHa', round(z.superficie_ha, 2), 'ndviMedia', round(z.ndvi_media, 3)),
				        'geometry', ST_AsGeoJSON(z.geom, 7)::json) ORDER BY z.numero), '[]'::json)
				    FROM (SELECT *, row_number() OVER (ORDER BY id) AS numero
				        FROM zona_anomala WHERE analisis_id = a.id) z))::text
				FROM\s""" + DEL_USUARIO + " JOIN resultado_ndvi r ON r.analisis_id = a.id WHERE a.id = :id")
				.param("id", id).param("usuarioId", usuarioId).query(String.class).optional();
	}

	Optional<byte[]> mapa(Long id, Long usuarioId) {
		return jdbc.sql("SELECT r.png FROM " + DEL_USUARIO
				+ " JOIN resultado_ndvi r ON r.analisis_id = a.id WHERE a.id = :id")
				.param("id", id).param("usuarioId", usuarioId).query(byte[].class).optional();
	}

	private static Analisis analisis(ResultSet fila) throws SQLException {
		Analisis.Resultado resultado = fila.getString("imagen_id") == null ? null
				: new Analisis.Resultado(fila.getString("imagen_id"),
						fila.getObject("adquirida_en", OffsetDateTime.class), fila.getDouble("porcentaje_valido"),
						fila.getDouble("ndvi_media"), fila.getDouble("ndvi_desvio"), fila.getDouble("ndvi_p10"),
						fila.getDouble("ndvi_p50"), fila.getDouble("ndvi_p90"), fila.getInt("zonas"),
						new Analisis.Limites(fila.getDouble("sur"), fila.getDouble("oeste"), fila.getDouble("norte"),
								fila.getDouble("este")));
		return new Analisis(fila.getLong("id"), fila.getObject("fecha_imagen", LocalDate.class),
				fila.getString("estado"), fila.getString("error_mensaje"), resultado);
	}

}
