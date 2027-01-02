package com.satag.backend.usuario;

/** Datos del usuario que salen por la API: nunca la contraseña ni su hash. */
record UsuarioRespuesta(Long id, String email, String nombre, boolean soloLectura) {
}
