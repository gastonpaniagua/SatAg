package com.satag.backend.lote;

import java.math.BigDecimal;

import com.fasterxml.jackson.annotation.JsonRawValue;

/** Un lote como lo devuelve la base. La geometría ya viene en GeoJSON y sale por la API sin transformarla. */
record Lote(Long id, Long establecimientoId, String nombre, @JsonRawValue String geometria, BigDecimal superficieHa) {
}
