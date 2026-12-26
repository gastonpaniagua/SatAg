# SatAg

[![CI](https://github.com/gastonpaniagua/SatAg/actions/workflows/ci.yml/badge.svg)](https://github.com/gastonpaniagua/SatAg/actions/workflows/ci.yml)

Sistema de monitoreo agrícola basado en imágenes satelitales **Sentinel-2**, procesadas con **Google Earth Engine**. Está orientado a analizar lotes agrícolas de Córdoba, Argentina, mediante índices de vegetación (NDVI).

> El NDVI permite identificar diferencias en la vegetación, pero no diagnostica por sí solo enfermedades, plagas ni deficiencias nutricionales.

## Demo

**[satag.onrender.com](https://satag.onrender.com)**: entrá con `demo@satag.example` y la contraseña `COMPLETAR-CONTRASEÑA`.

![Mapa de NDVI de un lote, con sus zonas y su evolución](docs/img/pagina-mapa-ndvi.png)

- Si nadie la usó en los últimos 15 minutos, tarda alrededor de un minuto en arrancar: la página avisa y sigue sola.
- Tiene dos lotes reales con un año de imágenes. Elegí uno, una fecha y "Ver informe".
- Los análisis nuevos pueden demorar horas, porque se procesan por tandas en un servicio gratuito.
- La cuenta es compartida: no cargues datos personales. Para probar por tu cuenta, creá la tuya.

![Informe de un lote, para imprimir o guardar como PDF](docs/img/pagina-informe.png)

## Estado actual

🔄 **Etapa 9 en cierre:** desde la página web se dibuja un lote en el mapa, se pide su análisis, se ven el NDVI, las zonas y su evolución, y se saca un informe para imprimir. Falta la última comprobación de la demo.

| Funcionalidad | Estado |
|---|---|
| Conexión con Google Earth Engine | Hecha |
| Definición de lotes (GeoJSON con validación) | Hecha (archivos en `data/` y API) |
| Búsqueda de imágenes Sentinel-2 de un lote | Hecha |
| Imagen en color real (RGB) del lote | Hecha (PNG estático) |
| Cálculo de NDVI | Hecha (sin nubes ni sombras) |
| Filtrado de nubes y sombras | Hecha (Cloud Score+) |
| Detección de anomalías | Hecha (zonas de NDVI bajo y alto; no indica la causa) |
| Análisis temporal | Hecha (serie del NDVI medio y mapa de diferencias) |
| Mapa interactivo | Hecha (dibujo de lotes, NDVI y zonas por fecha) |
| Backend (Spring Boot + PostGIS) | Hecha (usuarios, establecimientos y lotes) |
| Integración del backend con el análisis | Hecha (worker en Python, con cola en PostGIS) |
| Frontend (React + Leaflet) | Hecha |
| Informes | Hecha (para imprimir o guardar como PDF) |
| Demo publicada | En comprobación |

## Estructura del repositorio

```
SatAg/
├── .github/workflows/  # CI y worker de la demo (GitHub Actions)
├── backend/            # API (Spring Boot + PostGIS)
├── frontend/           # Página web (React + Leaflet)
├── processing/         # Procesamiento satelital (Python + Earth Engine)
│   ├── src/satag/      # Paquete satag: módulos y scripts
│   └── tests/          # Tests (pytest) y fixtures
├── data/               # Geometrías de lotes (GeoJSON)
├── docs/               # Documentación y decisiones técnicas
├── docker-compose.yml  # Sistema completo: base, API, worker y página web
└── render.yaml         # Demo: página y API en Render
```

## Cómo ejecutarlo

### Sistema completo con Docker

Requisitos: Docker y una [cuenta de servicio de Google](docs/02-integraciones-y-costos.md#credenciales) con acceso a Earth Engine.

```powershell
Copy-Item .env.example .env   # completar la contraseña, el proyecto y la ruta de la clave
docker compose up --build
```

La página queda en http://localhost:8090 y la API en http://localhost:8081 (se cambian con `PUERTO_WEB` y `PUERTO_API`). Los datos se conservan al apagar el sistema; `docker compose down -v` los borra.

### Análisis desde la consola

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
| `python -m satag.buscar_imagenes ../data/lote-arroyo-cabral-01.geojson` | Lista las imágenes Sentinel-2 de los últimos 90 días, con la nubosidad de la escena y el porcentaje del lote despejado (`--desde` / `--hasta` para cambiar el rango) |
| `python -m satag.ver_imagen ../data/lote-arroyo-cabral-01.geojson --fecha 2026-11-09` | Genera la imagen en color real del lote en `processing/output/` (`--mascara cloud-score` o `scl` resalta en magenta las nubes y sombras) |
| `python -m satag.comparar_mascaras ../data/lote-arroyo-cabral-01.geojson --fechas 2026-09-10 2026-10-15` | Compara las máscaras Cloud Score+ y SCL dentro del lote |
| `python -m satag.analizar_ndvi ../data/lote-arroyo-cabral-01.geojson --fecha 2026-11-09` | Calcula el NDVI del lote sin nubes ni sombras (requiere al menos el 80 % despejado): estadísticas en consola, zonas anómalas, mapa con leyenda, overlay, límites y GeoJSON de zonas para Leaflet en `processing/output/` |
| `python -m satag.ver_serie ../data/lote-arroyo-cabral-01.geojson` | Muestra la evolución del NDVI medio en los últimos 90 días (`--desde` / `--hasta` para cambiar el rango), con gráfico y CSV en `processing/output/` |
| `python -m satag.comparar_fechas ../data/lote-arroyo-cabral-01.geojson --inicial 2026-09-02 --final 2026-10-05` | Compara el NDVI entre dos fechas y genera el mapa de diferencias en `processing/output/` |

Ejemplos de lo que generan:

![Lote Arroyo Cabral 01, Sentinel-2C, 9/11/2026](docs/img/arroyo-cabral-01_2026-11-09_rgb.png)

![Zonas anómalas en el lote vecino, 2/9/2026](docs/img/arroyo-cabral-vecino-norte_2026-09-02_ndvi.png)

![Serie temporal del NDVI medio, septiembre a noviembre de 2026](docs/img/arroyo-cabral-01_2026-09-01_2026-11-30_serie.png)

### Backend

Requisitos: Java 21 y Docker en ejecución. Desde `backend`:

| Comando | Qué hace |
|---|---|
| `.\mvnw spring-boot:test-run` | Levanta la API en http://localhost:8081 con una base PostGIS descartable: los datos se borran al cerrarla |

| Ruta | Qué hace |
|---|---|
| `POST /api/usuarios` | Registro |
| `POST`, `GET` y `DELETE` de `/api/sesion` | Iniciar sesión, ver quién está conectado y cerrarla |
| `GET` y `POST` de `/api/establecimientos` | Listar y crear establecimientos |
| `GET`, `PUT` y `DELETE` de `/api/establecimientos/{id}` | Ver, editar y borrar uno |
| `GET` y `POST` de `/api/establecimientos/{id}/lotes` | Listar y crear lotes (polígono en GeoJSON) |
| `GET`, `PUT` y `DELETE` de `/api/lotes/{id}` | Ver, editar y borrar uno |
| `GET` y `POST` de `/api/lotes/{id}/solicitudes` | Listar y pedir análisis por rango de fechas |
| `GET /api/solicitudes/{id}` | Ver el avance de un pedido |
| `GET /api/lotes/{id}/analisis` | Análisis del lote por fecha, con sus estadísticas |
| `GET /api/analisis/{id}/zonas` | Zonas anómalas, en GeoJSON |
| `GET /api/analisis/{id}/mapa` | Mapa NDVI, en PNG |

La sesión usa una cookie `HttpOnly`. Los pedidos que modifican datos tienen que enviar el valor de la cookie `XSRF-TOKEN` en el encabezado `X-XSRF-TOKEN`.

### Frontend

Requisitos: Node.js 24 y la API en ejecución. Desde `frontend`:

| Comando | Qué hace |
|---|---|
| `npm ci` | Instala las dependencias |
| `npm run dev` | Levanta la página en http://localhost:5174, con recarga automática |

Usa la API de http://localhost:8081. Para usar otra: `$env:API_URL = "http://localhost:8082"`.

## Tests

| Comando | Qué corre |
|---|---|
| `python -m pytest` | Todos los tests; los de la base (`postgis`) necesitan Docker y los de Earth Engine en vivo (`ee`) se saltean si no hay `EE_PROJECT` |
| `python -m pytest -m "not ee"` | Solo los tests sin Earth Engine (lo que corre la CI) |
| `python -m pytest -m ee` | Solo los tests contra Earth Engine en vivo |
| `.\mvnw verify` (desde `backend`) | Los tests del backend contra PostGIS real (Testcontainers) |
| `npm test` (desde `frontend`) | Los tests de la página, con una API simulada |

## Tecnologías

- **Procesamiento:** Python 3.13, Earth Engine Python API, NumPy, Matplotlib
- **Backend:** Java 21, Spring Boot 4.2, Flyway, PostgreSQL 17 + PostGIS 3.7, Testcontainers
- **Integración:** psycopg, Docker Compose, nginx
- **Frontend:** React 19, TypeScript, Vite, Leaflet, Leaflet-Geoman, Vitest
- **Demo:** Render (página y API), Neon (base) y GitHub Actions (worker)

## Documentación

- [00 — Contexto y decisiones](docs/00-contexto-y-decisiones.md)
- [01 — Definición del producto](docs/01-definicion-producto.md)
- [02 — Integraciones y costos](docs/02-integraciones-y-costos.md)
- [03 — Modelo de datos](docs/03-modelo-de-datos.md)
- [04 — Flujo de procesamiento](docs/04-flujo-de-procesamiento.md)
- [05 — Historias de usuario](docs/05-historias-de-usuario.md)
- [06 — Estrategia de testing](docs/06-estrategia-de-testing.md)
- [07 — Plan de pruebas manuales](docs/07-plan-de-pruebas.md)
