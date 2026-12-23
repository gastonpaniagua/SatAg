package com.satag.backend.usuario;

import org.hibernate.exception.ConstraintViolationException;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.security.core.userdetails.UserDetailsService;
import org.springframework.security.core.userdetails.UsernameNotFoundException;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;

@Service
class UsuarioService implements UserDetailsService {

	private final UsuarioRepository usuarios;

	private final PasswordEncoder codificador;

	UsuarioService(UsuarioRepository usuarios, PasswordEncoder codificador) {
		this.usuarios = usuarios;
		this.codificador = codificador;
	}

	Usuario registrar(RegistroPedido pedido) {
		var usuario = new Usuario(pedido.email(), codificador.encode(pedido.password()), pedido.nombre());
		try {
			return usuarios.saveAndFlush(usuario);
		}
		catch (DataIntegrityViolationException error) {
			// Decide la base y no una consulta previa: así tampoco fallan dos registros simultáneos.
			if (error.getCause() instanceof ConstraintViolationException causa
					&& "usuario_email_unico".equals(causa.getConstraintName())) {
				throw new EmailYaRegistradoException();
			}
			throw error;
		}
	}

	/** Lo usa Spring Security al iniciar sesión. */
	@Override
	public UsuarioAutenticado loadUserByUsername(String email) {
		return usuarios.findByEmail(Usuario.normalizarEmail(email)).map(UsuarioAutenticado::new)
				.orElseThrow(() -> new UsernameNotFoundException("No hay una cuenta con ese email"));
	}

}
