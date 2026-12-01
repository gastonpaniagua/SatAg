# SatAg

[![CI](https://github.com/gastonpaniagua/SatAg/actions/workflows/ci.yml/badge.svg)](https://github.com/gastonpaniagua/SatAg/actions/workflows/ci.yml)

Sistema de monitoreo agrícola basado en imágenes satelitales **Sentinel-2**, procesadas con **Google Earth Engine**. Está orientado a analizar lotes agrícolas de Córdoba, Argentina, mediante índices de vegetación (NDVI).

> El NDVI permite identificar diferencias en la vegetación, pero no diagnostica por sí solo enfermedades, plagas ni deficiencias nutricionales.

## Estado actual

✅ **Etapa 2 cerrada:** NDVI del lote en la grilla nativa de 10 m, estadísticas (media, desvío y percentiles) y mapa con escala fija, más overlay y límites para Leaflet. Validado con un lote vecino con cultivo.

| Funcionalidad | Estado |
|---|---|
| Conexión con Google Earth Engine | Hecha |
| Definición de lotes (GeoJSON con validación) | Hecha (sin backend: archivos en `data/`) |
| Búsqueda de imágenes Sentinel-2 de un lote | Hecha |
| Imagen en color real (RGB) del lote | Hecha (PNG estático) |
| Cálculo de NDVI | Hecha (sin máscara de nubes: Etapa 3) |
| Filtrado de nubes y sombras | Pendiente (hoy solo se ve la nubosidad de toda la escena) |
| Detección de anomalías | Pendiente |
| Análisis temporal | Pendiente |
| Mapa interactivo | Pendiente |
| Backend (Spring Boot + PostGIS) | Pendiente |
| Frontend (React + Leaflet) | Pendiente |
| Informes | Pendiente |

![Lote Arroyo Cabral 01, Sentinel-2C, 9/11/2026](docs/img/arroyo-cabral-01_2026-11-09_rgb.png)

## Estructura del repositorio

```
SatAg/
├── .github/workflows/  # CI (GitHub Actions)
├── processing/         # Procesamiento satelital (Python + Earth Engine)
│   ├── src/satag/      # Paquete satag: módulos y scripts
│   └── tests/          # Tests (pytest) y fixtures
├── data/               # Geometrías de lotes (GeoJSON)
└── docs/               # Documentación y decisiones técnicas
```

## Cómo ejecutarlo

Requisitos: Python 3.13 y una cuenta de Google Earth Engine con un proyecto de Google Cloud registrado para uso no comercial.

```powershell
cd processing
py -V:3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
pip install -e . --no-deps
earthengine authenticate
$env:EE_PROJECT = "id-de-tu-proyecto"
```

Las variables de entorno están documentadas en [.env.example](.env.example).

Desde `processing`, con el entorno activado:

| Comando | Qué hace |
|---|---|
| `python -m satag.probar_conexion` | Verifica la conexión con Earth Engine |
| `python -m satag.inspeccionar_lote ../data/lote-arroyo-cabral-01.geojson` | Valida el lote y muestra superficie, perímetro y centroide |
| `python -m satag.buscar_imagenes ../data/lote-arroyo-cabral-01.geojson` | Lista las imágenes Sentinel-2 de los últimos 90 días (`--desde` / `--hasta` para cambiar el rango) |
| `python -m satag.ver_imagen ../data/lote-arroyo-cabral-01.geojson --fecha 2026-11-09` | Genera la imagen en color real del lote en `processing/output/` |
| `python -m satag.analizar_ndvi ../data/lote-arroyo-cabral-01.geojson --fecha 2026-11-09` | Calcula el NDVI del lote: estadísticas en consola, mapa con leyenda, overlay y límites para Leaflet en `processing/output/` |

## Tests

| Comando | Qué corre |
|---|---|
| `python -m pytest` | Todos los tests; los de Earth Engine en vivo (`ee`) se saltean si no hay `EE_PROJECT` |
| `python -m pytest -m "not ee"` | Solo los tests sin Earth Engine (lo que corre la CI) |
| `python -m pytest -m ee` | Solo los tests contra Earth Engine en vivo |

## Tecnologías

- **Procesamiento:** Python 3.13, Earth Engine Python API, NumPy, Matplotlib
- **Previstas:** Java + Spring Boot, PostgreSQL + PostGIS, React + Leaflet, Docker

## Documentación

- [00 — Contexto y decisiones](docs/00-contexto-y-decisiones.md)
- [01 — Definición del producto](docs/01-definicion-producto.md)
- [02 — Integraciones y costos](docs/02-integraciones-y-costos.md)
- [03 — Modelo de datos](docs/03-modelo-de-datos.md)
- [04 — Flujo de procesamiento](docs/04-flujo-de-procesamiento.md)
- [05 — Historias de usuario](docs/05-historias-de-usuario.md)
- [06 — Estrategia de testing](docs/06-estrategia-de-testing.md)
- [07 — Plan de pruebas manuales](docs/07-plan-de-pruebas.md)
