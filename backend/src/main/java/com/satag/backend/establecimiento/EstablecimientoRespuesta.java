package com.satag.backend.establecimiento;

record EstablecimientoRespuesta(Long id, String nombre, String localidad) {

	static EstablecimientoRespuesta de(Establecimiento e) {
		return new EstablecimientoRespuesta(e.getId(), e.getNombre(), e.getLocalidad());
	}

}
