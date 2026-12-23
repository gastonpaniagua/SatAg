"""Tests de la lectura de configuración para conectarse a Earth Engine.

No llaman a Earth Engine: leer_proyecto recibe el entorno como un diccionario.
"""

import pytest

from satag.conexion import FaltaConfiguracionError, leer_proyecto, leer_url_base


def test_devuelve_el_proyecto_de_la_variable_de_entorno():
    assert leer_proyecto({"EE_PROJECT": "mi-proyecto-123"}) == "mi-proyecto-123"


def test_quita_espacios_alrededor_del_valor():
    assert leer_proyecto({"EE_PROJECT": "  mi-proyecto-123 \n"}) == "mi-proyecto-123"


@pytest.mark.parametrize("entorno", [{}, {"EE_PROJECT": ""}, {"EE_PROJECT": "   "}])
def test_falla_si_la_variable_falta_o_esta_vacia(entorno):
    with pytest.raises(FaltaConfiguracionError, match="EE_PROJECT"):
        leer_proyecto(entorno)


def test_leer_url_base():
    assert leer_url_base({"DATABASE_URL": " postgresql://u:c@localhost/satag "}) == "postgresql://u:c@localhost/satag"
    with pytest.raises(FaltaConfiguracionError, match="DATABASE_URL"):
        leer_url_base({"DATABASE_URL": " "})
