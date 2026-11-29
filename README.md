# SatAg

Sistema de monitoreo agrícola basado en imágenes satelitales **Sentinel-2**, procesadas con **Google Earth Engine**. Está orientado a analizar lotes agrícolas de Córdoba, Argentina, mediante índices de vegetación (NDVI).

> El NDVI permite identificar diferencias en la vegetación, pero no diagnostica por sí solo enfermedades, plagas ni deficiencias nutricionales.

## Estado actual

🚧 **Etapa 1 en curso:** configuración del entorno Python y conexión con Google Earth Engine.

| Funcionalidad | Estado |
|---|---|
| Conexión con Google Earth Engine | Pendiente |
| Obtención de imágenes Sentinel-2 de un lote | Pendiente |
| Cálculo de NDVI | Pendiente |
| Filtrado de nubes y sombras | Pendiente |
| Detección de anomalías | Pendiente |
| Análisis temporal | Pendiente |
| Backend (Spring Boot + PostGIS) | Pendiente |
| Frontend (React + Leaflet) | Pendiente |
| Informes | Pendiente |

## Estructura del repositorio

```
SatAg/
├── processing/   # Procesamiento satelital (Python + Earth Engine)
├── data/         # Geometrías de lotes (GeoJSON)
└── docs/         # Documentación y decisiones técnicas
```

## Tecnologías

- **Procesamiento:** Python 3.13, Earth Engine Python API
- **Previstas:** Java + Spring Boot, PostgreSQL + PostGIS, React + Leaflet, Docker
