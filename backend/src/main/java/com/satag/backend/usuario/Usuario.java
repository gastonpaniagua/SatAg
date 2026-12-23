package com.satag.backend.usuario;

import java.util.Locale;

import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;

@Entity
public class Usuario {

	@Id
	@GeneratedValue(strategy = GenerationType.IDENTITY)
	private Long id;

	private String email;

	private String passwordHash;

	private String nombre;

	protected Usuario() {
	}

	Usuario(String email, String passwordHash, String nombre) {
		this.email = normalizarEmail(email);
		this.passwordHash = passwordHash;
		this.nombre = nombre.strip();
	}

	/** El email no distingue mayúsculas: se guarda y se busca siempre igual. */
	static String normalizarEmail(String email) {
		return email.strip().toLowerCase(Locale.ROOT);
	}

	public Long getId() {
		return id;
	}

	public String getEmail() {
		return email;
	}

	String getPasswordHash() {
		return passwordHash;
	}

	public String getNombre() {
		return nombre;
	}

}
