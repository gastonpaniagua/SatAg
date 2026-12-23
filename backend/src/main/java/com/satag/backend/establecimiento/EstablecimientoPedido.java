package com.satag.backend.establecimiento;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

record EstablecimientoPedido(
		@NotBlank(message = "El nombre es obligatorio")
		@Size(max = 100, message = "El nombre puede tener hasta 100 caracteres") String nombre,
		@Size(max = 100, message = "La localidad puede tener hasta 100 caracteres") String localidad) {
}
