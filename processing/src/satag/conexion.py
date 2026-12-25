"""Inicialización de Google Earth Engine, compartida por todos los scripts."""

import os
from collections.abc import Mapping

import ee
from google.oauth2 import service_account

VARIABLE_PROYECTO = "EE_PROJECT"
VARIABLE_BASE = "DATABASE_URL"
VARIABLE_CLAVE = "EE_CLAVE_JSON"
# Valor de ee.Initialize para usar lo guardado por "earthengine authenticate". None sería sin autenticar.
SESION_DEL_USUARIO = "persistent"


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


def leer_url_base(entorno: Mapping[str, str]) -> str:
    """Devuelve la dirección de la base de datos (postgresql://usuario:clave@servidor:puerto/base)."""
    url = entorno.get(VARIABLE_BASE, "").strip()
    if not url:
        raise FaltaConfiguracionError(f"Falta la variable de entorno {VARIABLE_BASE} con la dirección de la base de datos.")
    return url


def leer_credenciales(entorno: Mapping[str, str]) -> service_account.Credentials | str:
    """Credenciales de la cuenta de servicio, o el inicio de sesión del usuario si no está configurada (D2)."""
    ruta = entorno.get(VARIABLE_CLAVE, "").strip()
    if not ruta:
        return SESION_DEL_USUARIO
    try:
        return ee.ServiceAccountCredentials(key_file=ruta)
    except (OSError, ValueError) as error:
        # Sin el detalle del error: podría incluir parte de la clave.
        raise FaltaConfiguracionError(
            f"No se pudo leer la clave de la cuenta de servicio indicada en {VARIABLE_CLAVE} ({type(error).__name__})."
        ) from None


def inicializar_ee() -> str:
    """Abre la sesión con Earth Engine y devuelve el ID del proyecto usado."""
    proyecto = leer_proyecto(os.environ)
    ee.Initialize(credentials=leer_credenciales(os.environ), project=proyecto)
    return proyecto
