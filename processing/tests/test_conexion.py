"""Tests de la lectura de configuración para conectarse a Earth Engine.

No llaman a Earth Engine: leer_proyecto recibe el entorno como un diccionario.
"""

import json

import ee
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from satag.conexion import FaltaConfiguracionError, inicializar_ee, leer_credenciales, leer_proyecto, leer_url_base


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


@pytest.fixture
def clave_json(tmp_path):
    """Clave con el formato de Google, pero generada en el momento: no abre ninguna cuenta."""
    privada = rsa.generate_private_key(public_exponent=65537, key_size=2048).private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()
    )
    ruta = tmp_path / "clave_ee"  # sin extensión, como la monta Docker en /run/secrets
    ruta.write_text(json.dumps({
        "type": "service_account", "client_email": "worker@prueba.iam.gserviceaccount.com",
        "private_key": privada.decode(), "token_uri": "https://oauth2.googleapis.com/token",
    }))
    return ruta


def test_hu20_ca2_usa_la_cuenta_de_servicio_si_esta_configurada(clave_json, monkeypatch):
    recibido = {}
    monkeypatch.setattr(ee, "Initialize", lambda **datos: recibido.update(datos))
    monkeypatch.setenv("EE_PROJECT", "mi-proyecto")
    monkeypatch.setenv("EE_CLAVE_JSON", str(clave_json))

    inicializar_ee()

    assert recibido["project"] == "mi-proyecto"
    assert recibido["credentials"].service_account_email == "worker@prueba.iam.gserviceaccount.com"


@pytest.mark.parametrize("entorno", [{}, {"EE_CLAVE_JSON": " "}])
def test_sin_clave_usa_el_inicio_de_sesion_del_usuario(entorno):
    assert leer_credenciales(entorno) == "persistent"  # con None, Earth Engine recibe los pedidos sin autenticar


@pytest.mark.parametrize(
    ("contenido", "motivo"),
    [(None, "FileNotFoundError"), ("no es json", "JSONDecodeError"), ('{"private_key": "x"}', "MalformedError")],
)
def test_una_clave_ilegible_se_avisa_solo_con_el_tipo_de_error(tmp_path, contenido, motivo):
    ruta = tmp_path / "clave"
    if contenido:
        ruta.write_text(contenido)

    # El texto termina ahí: el detalle del error podría incluir parte de la clave.
    with pytest.raises(FaltaConfiguracionError, match=rf"EE_CLAVE_JSON \({motivo}\)\.$"):
        leer_credenciales({"EE_CLAVE_JSON": str(ruta)})
