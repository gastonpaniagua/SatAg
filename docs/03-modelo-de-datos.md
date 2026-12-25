# 03 — Modelo de datos

PostgreSQL + PostGIS. Geometrías guardadas en EPSG:4326 (D5); superficies calculadas con `geography`. Fechas y horas en UTC (`timestamptz`).

`usuario`, `establecimiento` y `lote` ya existen (migración V2, Etapa 6). Las demás tablas son el modelo previsto: se crean en la Etapa 7 y pueden ajustarse.

## Tablas

### usuario
| Columna | Tipo | Notas |
|---|---|---|
| id | bigint PK | |
| email | text | UNIQUE; CHECK en minúsculas |
| password_hash | text | |
| nombre | text | |
| creado_en | timestamptz | |

### establecimiento
| Columna | Tipo | Notas |
|---|---|---|
| id | bigint PK | |
| usuario_id | bigint FK → usuario | Cada usuario ve solo lo suyo |
| nombre | text | UNIQUE por usuario |
| localidad | text | |
| creado_en | timestamptz | |

### lote
| Columna | Tipo | Notas |
|---|---|---|
| id | bigint PK | |
| establecimiento_id | bigint FK → establecimiento | Un establecimiento con lotes no se puede borrar |
| nombre | text | UNIQUE por establecimiento |
| geom | geometry(Polygon, 4326) | CHECK `ST_IsValid(geom)` y no vacía; índice GIST. La API además exige que no tenga huecos y que esté dentro de Córdoba, igual que el procesamiento |
| superficie_ha | numeric | Columna generada: `ST_Area(geom::geography) / 10000` |
| creado_en | timestamptz | |

### solicitud_analisis (pedido del usuario)
| Columna | Tipo | Notas |
|---|---|---|
| id | bigint PK | |
| lote_id | bigint FK → lote | |
| desde / hasta | date | Rango pedido (UTC, ambos inclusive) |
| estado | text | CHECK: `pendiente`, `en_proceso`, `hecha`, `sin_imagenes`, `error` |
| intentos | int | |
| error_mensaje | text | |
| creado_en / iniciado_en / terminado_en | timestamptz | |

- CHECK (desde ≤ hasta).
- El worker busca las imágenes del rango y crea un `analisis` por cada una (doc 04).

### analisis (procesamiento de una imagen)
| Columna | Tipo | Notas |
|---|---|---|
| id | bigint PK | |
| solicitud_id | bigint FK → solicitud_analisis | |
| lote_id | bigint FK → lote | |
| fecha_imagen | date | Fecha UTC de la imagen Sentinel-2 |
| estado | text | CHECK: `pendiente`, `en_proceso`, `hecho`, `error`, `sin_datos` |
| intentos | int | |
| error_mensaje | text | Nulo salvo en `error` |
| creado_en / iniciado_en / terminado_en | timestamptz | |

- UNIQUE (lote_id, fecha_imagen): un análisis por lote y fecha.
- Índice parcial sobre `estado = 'pendiente'` para que el worker tome pedidos con `FOR UPDATE SKIP LOCKED` (D1).
- `sin_datos`: la imagen no tiene suficientes píxeles válidos dentro del lote (nubes).

### resultado_ndvi (1 a 1 con analisis)
| Columna | Tipo | Notas |
|---|---|---|
| analisis_id | bigint PK, FK → analisis | |
| imagen_id | text | `system:index` de Earth Engine: trazabilidad |
| adquirida_en | timestamptz | Hora UTC de la toma |
| pixeles_total / pixeles_validos | int | |
| ndvi_media, ndvi_desvio, ndvi_p10, ndvi_p50, ndvi_p90 | numeric | Sobre píxeles válidos |
| png_ruta | text | Mapa NDVI coloreado (D8): nombre del archivo en la carpeta compartida |
| png_limites | geometry(Polygon, 4326) | Rectángulo para `imageOverlay` |

### zona_anomala
| Columna | Tipo | Notas |
|---|---|---|
| id | bigint PK | |
| analisis_id | bigint FK → analisis | |
| tipo | text | CHECK: `baja`, `alta` |
| geom | geometry(Polygon, 4326) | Una zona es un único polígono (D23), con sus huecos; índice GIST |
| superficie_ha | numeric | |
| ndvi_media | numeric | |

## Relaciones
usuario 1—N establecimiento 1—N lote 1—N solicitud_analisis 1—N analisis 1—1 resultado_ndvi; analisis 1—N zona_anomala.

## Decisiones del modelo
- La serie temporal (Etapa 5) se obtiene consultando los análisis de un lote por rango de fechas: no requiere una tabla propia.
- El método y los umbrales de anomalía se definen en la Etapa 4; si hace falta guardarlos por análisis, se agregan columnas en ese momento.
- Aislamiento de datos: toda consulta filtra por el usuario dueño. Se prueba contra PostGIS real (Testcontainers).
