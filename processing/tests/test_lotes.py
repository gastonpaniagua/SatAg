"""Tests unitarios de la validación de lotes (HU-01, CA1 a CA5). No usan Earth Engine.

Cada test parte de una copia nueva del fixture, la modifica y la escribe en tmp_path
(una carpeta temporal propia de ese test): ningún test comparte datos con otro.
"""

import json
from pathlib import Path

import pytest

from conftest import CARPETA_DATA, CARPETA_FIXTURES
from satag.lotes import LoteInvalidoError, leer_anillo

# Esquinas del cuadrado del fixture: A abajo-izq, B abajo-der, C arriba-der, D arriba-izq.
A, B, C, D = [-63.400, -32.520], [-63.398, -32.520], [-63.398, -32.518], [-63.400, -32.518]


def fixture_valido() -> dict:
    return json.loads((CARPETA_FIXTURES / "lote_valido.geojson").read_text(encoding="utf-8"))


def con_anillo(anillo: list) -> dict:
    datos = fixture_valido()
    datos["features"][0]["geometry"]["coordinates"] = [anillo]
    return datos


def escribir(tmp_path: Path, datos: dict) -> Path:
    ruta = tmp_path / "lote.geojson"
    ruta.write_text(json.dumps(datos), encoding="utf-8")
    return ruta


# --- CA1: acepta un FeatureCollection con un Polygon válido ---------------------------

def test_ca1_lote_valido_devuelve_propiedades_y_vertices(tmp_path):
    propiedades, anillo = leer_anillo(escribir(tmp_path, fixture_valido()))

    assert propiedades["id"] == "fixture-cuadrado"
    assert anillo == [tuple(A), tuple(B), tuple(C), tuple(D), tuple(A)]


def test_ca1_poligono_concavo_no_se_confunde_con_un_cruce(tmp_path):
    # Forma de "L", como el entrante del casco en el lote real: cóncava pero válida.
    anillo = [A, B, [-63.398, -32.519], [-63.399, -32.519], [-63.399, -32.518], D, A]
    _, resultado = leer_anillo(escribir(tmp_path, con_anillo(anillo)))
    assert len(resultado) == 7


def test_ca1_el_lote_real_de_data_es_valido():
    propiedades, anillo = leer_anillo(CARPETA_DATA / "lote-arroyo-cabral-01.geojson")
    assert propiedades["id"] == "arroyo-cabral-01"
    assert len(anillo) - 1 == 25


# --- CA2: anillo no cerrado ------------------------------------------------------------

def test_ca2_rechaza_anillo_no_cerrado(tmp_path):
    with pytest.raises(LoteInvalidoError, match="no está cerrado"):
        leer_anillo(escribir(tmp_path, con_anillo([A, B, C, D])))


# --- CA3: fuera de Córdoba / coordenadas invertidas ------------------------------------

def test_ca3_coordenadas_invertidas_sugiere_el_orden_correcto(tmp_path):
    invertido = [[lat, lon] for lon, lat in [A, B, C, D, A]]
    with pytest.raises(LoteInvalidoError, match=r"invertidas.*\[longitud, latitud\]"):
        leer_anillo(escribir(tmp_path, con_anillo(invertido)))


@pytest.mark.parametrize(
    "punto",
    [
        pytest.param([-65.0, -40.0], id="al-sur-latitud-fuera"),
        pytest.param([-58.0, -34.0], id="al-este-longitud-fuera"),
    ],
)
def test_ca3_rechaza_un_punto_fuera_de_cordoba(tmp_path, punto):
    with pytest.raises(LoteInvalidoError, match="fuera de Córdoba"):
        leer_anillo(escribir(tmp_path, con_anillo([A, B, punto, D, A])))


# --- CA4: borde que se cruza a sí mismo ------------------------------------------------

def test_ca4_rechaza_un_mono_e_indica_los_lados_que_se_cruzan(tmp_path):
    # A → B → D → C → A: los lados 1 (B-D) y 3 (C-A) son las diagonales y se cruzan.
    with pytest.raises(LoteInvalidoError, match="entre los lados 1 y 3"):
        leer_anillo(escribir(tmp_path, con_anillo([A, B, D, C, A])))


# --- CA5: estructuras no soportadas ----------------------------------------------------

def test_ca5_rechaza_si_no_es_feature_collection(tmp_path):
    feature = fixture_valido()["features"][0]
    with pytest.raises(LoteInvalidoError, match="FeatureCollection"):
        leer_anillo(escribir(tmp_path, feature))


@pytest.mark.parametrize("cantidad", [0, 2])
def test_ca5_rechaza_si_no_hay_exactamente_un_feature(tmp_path, cantidad):
    datos = fixture_valido()
    datos["features"] = datos["features"] * cantidad
    with pytest.raises(LoteInvalidoError, match="exactamente un Feature"):
        leer_anillo(escribir(tmp_path, datos))


def test_ca5_rechaza_una_geometria_que_no_es_poligono(tmp_path):
    datos = fixture_valido()
    datos["features"][0]["geometry"] = {"type": "Point", "coordinates": A}
    with pytest.raises(LoteInvalidoError, match="Polygon"):
        leer_anillo(escribir(tmp_path, datos))


def test_ca5_rechaza_un_poligono_con_huecos(tmp_path):
    hueco = [[-63.3995, -32.5195], [-63.3985, -32.5195], [-63.3985, -32.5185], [-63.3995, -32.5195]]
    datos = fixture_valido()
    datos["features"][0]["geometry"]["coordinates"].append(hueco)
    with pytest.raises(LoteInvalidoError, match="huecos"):
        leer_anillo(escribir(tmp_path, datos))


def test_ca5_rechaza_menos_de_tres_vertices(tmp_path):
    with pytest.raises(LoteInvalidoError, match="menos de 3 vértices"):
        leer_anillo(escribir(tmp_path, con_anillo([A, B, A])))
