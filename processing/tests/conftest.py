"""Configuración compartida de pytest.

- Rutas a los datos de prueba.
- Los tests marcados con @pytest.mark.ee necesitan Earth Engine en vivo: si no hay
  EE_PROJECT se saltean (así la CI y cualquier equipo sin credenciales no fallan).
"""

import os
from pathlib import Path

import pytest

CARPETA_FIXTURES = Path(__file__).parent / "fixtures"
CARPETA_DATA = Path(__file__).resolve().parents[2] / "data"


def pytest_collection_modifyitems(config, items):
    """Agrega un 'skip' a los tests `ee` cuando falta EE_PROJECT."""
    if os.environ.get("EE_PROJECT", "").strip():
        return
    saltear = pytest.mark.skip(reason="sin EE_PROJECT: test de Earth Engine en vivo")
    for item in items:
        if item.get_closest_marker("ee"):
            item.add_marker(saltear)


@pytest.fixture(scope="session")
def earth_engine():
    """Inicializa Earth Engine una sola vez para todos los tests `ee` de la corrida."""
    from satag.conexion import inicializar_ee

    inicializar_ee()
