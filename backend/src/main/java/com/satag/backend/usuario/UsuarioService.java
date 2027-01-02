package com.satag.backend.usuario;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.security.core.userdetails.UserDetailsService;
import org.springframework.security.core.userdetails.UsernameNotFoundException;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;

import com.satag.backend.comun.Restricciones;

@Service
class UsuarioService implements UserDetailsService {

	private final UsuarioRepository usuarios;

	private final PasswordEncoder codificador;

	/** Vacío si no hay demo. */
	private final String emailDemo;

	UsuarioService(UsuarioRepository usuarios, PasswordEncoder codificador,
			@Value("${satag.demo.email}") String emailDemo) {
		this.usuarios = usuarios;
		this.codificador = codificador;
		this.emailDemo = Usuario.normalizarEmail(emailDemo);
	}

	Usuario registrar(RegistroPedido pedido) {
		var usuario = new Usuario(pedido.email(), codificador.encode(pedido.password()), pedido.nombre());
		try {
			return usuarios.saveAndFlush(usuario);
		}
		catch (DataIntegrityViolationException error) {
			// Decide la base y no una consulta previa: así tampoco fallan dos registros simultáneos.
			if (Restricciones.fallo(error, "usuario_email_unico")) {
				throw new EmailYaRegistradoException();
			}
			throw error;
		}
	}

	/** Lo usa Spring Security al iniciar sesión. */
	@Override
	public UsuarioAutenticado loadUserByUsername(String email) {
		return usuarios.findByEmail(Usuario.normalizarEmail(email)).map(this::autenticado)
				.orElseThrow(() -> new UsernameNotFoundException("No hay una cuenta con ese email"));
	}

	/** La cuenta que se abre sin contraseña. */
	UsuarioAutenticado demo() {
		return usuarios.findByEmail(emailDemo).map(this::autenticado).orElseThrow(DemoNoDisponibleException::new);
	}

	/** La demo es de solo lectura se entre como se entre: su contraseña es pública. */
	private UsuarioAutenticado autenticado(Usuario usuario) {
		return new UsuarioAutenticado(usuario, usuario.getEmail().equals(emailDemo));
	}

}
