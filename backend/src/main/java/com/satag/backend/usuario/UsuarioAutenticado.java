package com.satag.backend.usuario;

import java.util.List;

import org.springframework.security.core.GrantedAuthority;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.security.core.userdetails.User;

/** Quién inició sesión. Lleva el id para filtrar los datos por dueño sin volver a buscar el usuario. */
public class UsuarioAutenticado extends User {

	/** Permiso para crear, cambiar y borrar. Lo tienen todas las cuentas, salvo la de la demo. */
	public static final String ESCRITURA = "ESCRITURA";

	private final Long id;

	private final String nombre;

	UsuarioAutenticado(Usuario usuario, boolean soloLectura) {
		super(usuario.getEmail(), usuario.getPasswordHash(), permisos(soloLectura));
		this.id = usuario.getId();
		this.nombre = usuario.getNombre();
	}

	private static List<GrantedAuthority> permisos(boolean soloLectura) {
		return soloLectura ? List.of() : List.of(new SimpleGrantedAuthority(ESCRITURA));
	}

	public Long getId() {
		return id;
	}

	public String getNombre() {
		return nombre;
	}

	boolean isSoloLectura() {
		return getAuthorities().stream().noneMatch(permiso -> ESCRITURA.equals(permiso.getAuthority()));
	}

}
