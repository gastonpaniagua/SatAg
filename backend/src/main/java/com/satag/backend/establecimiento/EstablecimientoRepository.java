package com.satag.backend.establecimiento;

import java.util.List;
import java.util.Optional;

import org.springframework.data.repository.Repository;

/**
 * Toda búsqueda pide el usuario dueño. Extiende Repository y no JpaRepository a propósito: así no existen
 * findById ni findAll, que traerían datos de otros usuarios.
 */
interface EstablecimientoRepository extends Repository<Establecimiento, Long> {

	List<Establecimiento> findByUsuarioIdOrderByNombre(Long usuarioId);

	Optional<Establecimiento> findByIdAndUsuarioId(Long id, Long usuarioId);

	Establecimiento save(Establecimiento establecimiento);

	void delete(Establecimiento establecimiento);

	void flush();

}
