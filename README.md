# SatAg

Sistema de monitoreo agrícola basado en imágenes satelitales **Sentinel-2**, procesadas con **Google Earth Engine**. Está orientado a analizar lotes agrícolas de Córdoba, Argentina, mediante índices de vegetación (NDVI).

> El NDVI permite identificar diferencias en la vegetación, pero no diagnostica por sí solo enfermedades, plagas ni deficiencias nutricionales.

## Estado actual

✅ **Etapa 1 cerrada:** conexión con Earth Engine, definición de un lote real e imagen Sentinel-2 en color real.

| Funcionalidad | Estado |
|---|---|
| Conexión con Google Earth Engine | Hecha |
| Definición de lotes (GeoJSON con validación) | Hecha (sin backend: archivos en `data/`) |
| Búsqueda de imágenes Sentinel-2 de un lote | Hecha |
| Imagen en color real (RGB) del lote | Hecha (PNG estático) |
| Cálculo de NDVI | Pendiente |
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
├── processing/   # Procesamiento satelital (Python + Earth Engine)
│   └── src/      # Scripts y módulos
├── data/         # Geometrías de lotes (GeoJSON)
└── docs/         # Documentación y decisiones técnicas
```

## Cómo ejecutarlo

Requisitos: Python 3.13 y una cuenta de Google Earth Engine con un proyecto de Google Cloud registrado para uso no comercial.

```powershell
cd processing
py -V:3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
earthengine authenticate
$env:EE_PROJECT = "id-de-tu-proyecto"
```

| Script | Qué hace |
|---|---|
| `python src/test_connection.py` | Verifica la conexión con Earth Engine |
| `python src/inspeccionar_lote.py ../data/lote-arroyo-cabral-01.geojson` | Valida el lote y muestra superficie, perímetro y centroide |
| `python src/buscar_imagenes.py ../data/lote-arroyo-cabral-01.geojson` | Lista las imágenes Sentinel-2 de los últimos 90 días (`--desde` / `--hasta` para cambiar el rango) |
| `python src/ver_imagen.py ../data/lote-arroyo-cabral-01.geojson --fecha 2026-11-09` | Genera la imagen en color real del lote en `processing/output/` |

## Tecnologías

- **Procesamiento:** Python 3.13, Earth Engine Python API
- **Previstas:** Java + Spring Boot, PostgreSQL + PostGIS, React + Leaflet, Docker

## Documentación

- [Decisiones técnicas](docs/01-decisiones-tecnicas.md)
