package com.satag.backend.comun;

import java.lang.annotation.ElementType;
import java.lang.annotation.Retention;
import java.lang.annotation.RetentionPolicy;
import java.lang.annotation.Target;
import java.nio.charset.StandardCharsets;

import jakarta.validation.Constraint;
import jakarta.validation.ConstraintValidator;
import jakarta.validation.ConstraintValidatorContext;
import jakarta.validation.Payload;

/** Largo máximo de un texto en bytes UTF-8: una letra con acento ocupa dos. */
@Target({ ElementType.FIELD, ElementType.PARAMETER })
@Retention(RetentionPolicy.RUNTIME)
@Constraint(validatedBy = MaximoBytes.Validador.class)
public @interface MaximoBytes {

	int value();

	String message();

	Class<?>[] groups() default {};

	Class<? extends Payload>[] payload() default {};

	class Validador implements ConstraintValidator<MaximoBytes, String> {

		private int maximo;

		@Override
		public void initialize(MaximoBytes restriccion) {
			maximo = restriccion.value();
		}

		@Override
		public boolean isValid(String texto, ConstraintValidatorContext contexto) {
			return texto == null || texto.getBytes(StandardCharsets.UTF_8).length <= maximo;
		}

	}

}
