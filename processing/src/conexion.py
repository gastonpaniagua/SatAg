"""Inicialización de Google Earth Engine, compartida por todos los scripts."""

import os
import sys

import ee


def inicializar_ee() -> str:
    """Abre la sesión con Earth Engine y devuelve el ID del proyecto usado.

    El ID se lee de la variable de entorno EE_PROJECT para no dejarlo en el código.
    """
    project = os.environ.get("EE_PROJECT")
    if not project:
        sys.exit("Falta la variable de entorno EE_PROJECT con el ID de tu proyecto de Google Cloud.")
    ee.Initialize(project=project)
    return project
