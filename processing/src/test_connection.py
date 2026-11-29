"""Verifica que Python puede conectarse a Google Earth Engine.

Uso (desde la carpeta processing, con el venv activado):
    $env:EE_PROJECT = "id-de-tu-proyecto"
    python src/test_connection.py
"""

import os
import sys

import ee


def main() -> None:
    # El ID del proyecto de Google Cloud se lee de una variable de entorno
    # para no dejarlo escrito en el código (mismo criterio que application.properties).
    project = os.environ.get("EE_PROJECT")
    if not project:
        sys.exit("Falta la variable de entorno EE_PROJECT con el ID de tu proyecto de Google Cloud.")

    # Abre la sesión con Earth Engine usando las credenciales guardadas
    # por `earthengine authenticate` y el proyecto indicado.
    ee.Initialize(project=project)

    # ee.Number(1).add(1) NO se calcula acá: arma una operación que vive en el servidor.
    # .getInfo() la envía a Google, la ejecuta allá y trae el resultado a Python.
    resultado = ee.Number(1).add(1).getInfo()

    print(f"Conexión OK con el proyecto '{project}'. El servidor calculó 1 + 1 = {resultado}")


if __name__ == "__main__":
    main()
