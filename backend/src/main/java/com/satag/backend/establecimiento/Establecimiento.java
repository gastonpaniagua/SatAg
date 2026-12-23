package com.satag.backend.establecimiento;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;

@Entity
public class Establecimiento {

	@Id
	@GeneratedValue(strategy = GenerationType.IDENTITY)
	private Long id;

	/** El dueño: se define al crearlo y no cambia. */
	@Column(updatable = false)
	private Long usuarioId;

	private String nombre;

	private String localidad;

	protected Establecimiento() {
	}

	Establecimiento(Long usuarioId, String nombre, String localidad) {
		this.usuarioId = usuarioId;
		cambiarDatos(nombre, localidad);
	}

	final void cambiarDatos(String nombre, String localidad) {
		this.nombre = nombre.strip();
		this.localidad = localidad == null || localidad.isBlank() ? null : localidad.strip();
	}

	public Long getId() {
		return id;
	}

	public String getNombre() {
		return nombre;
	}

	public String getLocalidad() {
		return localidad;
	}

}
