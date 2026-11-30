"""Inicialización de Google Earth Engine, compartida por todos los scripts."""

import os
from collections.abc import Mapping

import ee

VARIABLE_PROYECTO = "EE_PROJECT"


class FaltaConfiguracionError(RuntimeError):
    """Falta una variable de entorno necesaria para conectarse."""


def leer_proyecto(entorno: Mapping[str, str]) -> str:
    """Devuelve el ID del proyecto de Google Cloud leído del entorno.

    Recibe el entorno como parámetro (en vez de leer os.environ adentro)
    para poder testearla con un diccionario, sin tocar las variables reales.
    """
    proyecto = entorno.get(VARIABLE_PROYECTO, "").strip()
    if not proyecto:
        raise FaltaConfiguracionError(
            f"Falta la variable de entorno {VARIABLE_PROYECTO} con el ID de tu proyecto de Google Cloud."
        )
    return proyecto


def inicializar_ee() -> str:
    """Abre la sesión con Earth Engine y devuelve el ID del proyecto usado."""
    proyecto = leer_proyecto(os.environ)
    ee.Initialize(project=proyecto)
    return proyecto
