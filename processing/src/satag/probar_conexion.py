"""Verifica que Python puede conectarse a Google Earth Engine.

Uso (desde la carpeta processing, con el venv activado):
    $env:EE_PROJECT = "id-de-tu-proyecto"
    python -m satag.probar_conexion
"""

import sys

import ee

from satag.conexion import FaltaConfiguracionError, inicializar_ee


def main() -> None:
    try:
        project = inicializar_ee()
    except FaltaConfiguracionError as error:
        sys.exit(str(error))

    # ee.Number(1).add(1) NO se calcula acá: arma una operación que vive en el servidor.
    # .getInfo() la envía a Google, la ejecuta allá y trae el resultado a Python.
    resultado = ee.Number(1).add(1).getInfo()

    print(f"Conexión OK con el proyecto '{project}'. El servidor calculó 1 + 1 = {resultado}")


if __name__ == "__main__":
    main()
