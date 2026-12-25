# 06 — Estrategia de testing

## Principios
- Los tests unitarios no llaman a Earth Engine ni a la red: usan datos chicos fijos (fixtures).
- Lo espacial, las constraints, las transacciones y el aislamiento de datos se prueban contra **PostGIS real** (Testcontainers), nunca con mocks ni H2.
- Sin tests frágiles: sin esperas fijas, sin depender de la fecha u hora real (la fecha se pasa como parámetro), sin depender del orden y sin datos compartidos entre tests.
- Cada paso incluye **mutaciones**: se rompe a propósito una línea clave, se comprueba que un test falla y se restaura (con copia previa y comparación al final).

## Python (processing)
| Tipo | Qué cubre | Cómo | Dónde corre |
|---|---|---|---|
| Unitario | Validación de lotes, estadísticas, anomalías, colores y leyenda, argumentos | pytest + fixtures en `processing/tests/fixtures` (GeoJSON chicos, matrices de NDVI de pocos píxeles) | Local y CI |
| Integración Earth Engine | Búsqueda de imágenes, máscara, NDVI contra datos reales | pytest con marca `ee`; se saltean si no hay `EE_PROJECT` | Solo local (`pytest -m ee`) |
| Integración PostGIS | Toma de trabajos con SKIP LOCKED, reintentos, rescate, transacción del resultado, validez de las zonas | pytest con marca `postgis`: Testcontainers con las migraciones del backend (D29). Necesitan Docker en ejecución | Local y CI |

- Los tests `ee` usan **rangos de fechas pasados y fijos** y comparan con tolerancia (por ejemplo, la superficie del lote: 87,64 ha ± 0,1), porque el catálogo puede reprocesarse.
- La CI corre `pytest -m "not ee"`: no tiene credenciales de Earth Engine.

## Java (backend, Etapa 6 en adelante)
| Tipo | Cómo |
|---|---|
| Repositorios, constraints, consultas espaciales | `@DataJpaTest` / `@SpringBootTest` + Testcontainers (imagen de PostGIS) |
| Controladores y seguridad | MockMvc + Spring Security Test |
| Aislamiento entre usuarios | Tests que intentan leer datos de otro usuario y esperan 404/403 |

## Frontend (Etapa 8)
Vitest + React Testing Library, con una API simulada. Del mapa se comprueba qué lotes, capas y zonas tiene, y qué encuadra; cómo se ve se revisa en los casos manuales del doc 07.

## Validación de resultados (dominio)
Los resultados satelitales también se validan **a ojo y con criterio agronómico**, en casos manuales del doc 07: por ejemplo, que la máscara cubra las nubes que se ven en la imagen RGB, o que el NDVI de un lote en barbecho sea menor que el de un lote vecino con cultivo.

## CI (GitHub Actions)
- Python 3.13 → instala `requirements.txt` y `requirements-dev.txt` → `pytest -m "not ee"`.
- Desde la Etapa 6, además: Maven con Testcontainers.
- Desde la Etapa 7, además: construye las imágenes de Docker y levanta la base y la API con Compose.
- Desde la Etapa 8, además: compila y prueba el frontend, y comprueba que la página cargue y llegue a la API.
- Un paso se cierra solo con **push hecho y CI verde**.
