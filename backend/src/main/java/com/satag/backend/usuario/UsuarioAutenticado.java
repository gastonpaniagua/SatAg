package com.satag.backend.usuario;

import java.util.List;

import org.springframework.security.core.userdetails.User;

/** Quién inició sesión. Lleva el id para filtrar los datos por dueño sin volver a buscar el usuario. */
public class UsuarioAutenticado extends User {

	private final Long id;

	private final String nombre;

	UsuarioAutenticado(Usuario usuario) {
		super(usuario.getEmail(), usuario.getPasswordHash(), List.of());
		this.id = usuario.getId();
		this.nombre = usuario.getNombre();
	}

	public Long getId() {
		return id;
	}

	public String getNombre() {
		return nombre;
	}

}
