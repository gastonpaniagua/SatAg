"""Verifica que Python puede conectarse a Google Earth Engine.

Uso (desde la carpeta processing, con el venv activado):
    $env:EE_PROJECT = "id-de-tu-proyecto"
    python src/test_connection.py
"""

import ee

from conexion import inicializar_ee


def main() -> None:
    project = inicializar_ee()

    # ee.Number(1).add(1) NO se calcula acá: arma una operación que vive en el servidor.
    # .getInfo() la envía a Google, la ejecuta allá y trae el resultado a Python.
    resultado = ee.Number(1).add(1).getInfo()

    print(f"Conexión OK con el proyecto '{project}'. El servidor calculó 1 + 1 = {resultado}")


if __name__ == "__main__":
    main()
