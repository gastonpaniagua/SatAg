package com.satag.backend.lote;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;

record LotePedido(
		@NotBlank(message = "El nombre es obligatorio")
		@Size(max = 100, message = "El nombre puede tener hasta 100 caracteres") String nombre,
		@NotNull(message = "El polígono es obligatorio") PoligonoGeoJson geometria) {
}
