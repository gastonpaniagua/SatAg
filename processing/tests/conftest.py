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


CARPETA_MIGRACIONES = Path(__file__).resolve().parents[2] / "backend/src/main/resources/db/migration"


@pytest.fixture(scope="session")
def url_base():
    """Base PostGIS real y descartable, con el mismo esquema que crea Flyway en el backend."""
    import psycopg
    from testcontainers.community.postgres import PostgresContainer

    def version(ruta: Path) -> int:
        return int(ruta.name.split("__")[0].removeprefix("V"))

    with PostgresContainer("postgis/postgis:17-3.7", driver=None) as contenedor:
        url = contenedor.get_connection_url()
        with psycopg.connect(url) as conexion:
            for migracion in sorted(CARPETA_MIGRACIONES.glob("V*.sql"), key=version):
                conexion.execute(migracion.read_text(encoding="utf-8"))
        yield url


@pytest.fixture
def conectar(url_base):
    """Abre conexiones a una base vacía: cada test arranca sin datos de los demás."""
    import psycopg

    abiertas = []

    def abrir():
        abiertas.append(psycopg.connect(url_base, autocommit=True))
        return abiertas[-1]

    abrir().execute("TRUNCATE usuario CASCADE")
    yield abrir
    for conexion in abiertas:
        conexion.close()
