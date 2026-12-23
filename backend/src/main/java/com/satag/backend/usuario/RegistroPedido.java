package com.satag.backend.usuario;

import com.satag.backend.comun.MaximoBytes;

import jakarta.validation.constraints.Email;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;

record RegistroPedido(
		@NotBlank(message = "El email es obligatorio")
		@Email(message = "El email no es válido") String email,
		// bcrypt no admite más de 72 bytes.
		@NotNull(message = "La contraseña es obligatoria")
		@Size(min = 8, message = "La contraseña debe tener al menos 8 caracteres")
		@MaximoBytes(value = 72, message = "La contraseña es demasiado larga (máximo: 72 bytes)") String password,
		@NotBlank(message = "El nombre es obligatorio")
		@Size(max = 100, message = "El nombre puede tener hasta 100 caracteres") String nombre) {
}
