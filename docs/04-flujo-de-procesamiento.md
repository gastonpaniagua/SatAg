# 04 — Flujo de procesamiento

Cómo un pedido del usuario se convierte en resultados. Lo ejecuta el worker Python (D1), comunicándose con Spring solo a través de PostGIS.

## Flujo general
1. El usuario pide el análisis de un lote para un rango de fechas. Spring inserta una `solicitud_analisis` en estado `pendiente`.
2. El worker toma la solicitud, busca en Earth Engine las imágenes Sentinel-2 del lote en ese rango y crea un `analisis` `pendiente` por cada imagen.
3. El worker toma cada `analisis`, lo procesa y guarda el resultado.
4. Spring y el front leen los resultados de PostGIS, y los mapas de una carpeta compartida (`CARPETA_MAPAS`).

## Estados de la solicitud
    pendiente → en_proceso → hecha          (se crearon los análisis)
                           → sin_imagenes   (no hay imágenes en el rango)
                           → error          (agotó los reintentos)

## Estados del análisis
    pendiente → en_proceso → hecho      (resultado_ndvi + zonas guardados)
                           → sin_datos  (muy pocos píxeles válidos en el lote: nubes)
                           → error      (agotó los reintentos)

## Procesamiento de un análisis (pasos del worker)
1. Leer la geometría del lote y aplicar el buffer interior.
2. Obtener la imagen de esa fecha y aplicarle la máscara de nubes y sombras (Etapa 3).
3. Calcular el NDVI en Earth Engine y bajar los píxeles del lote (D6).
4. Si el porcentaje de píxeles válidos es menor al mínimo, marcar `sin_datos` (mínimo: 80 %, D21).
5. Calcular estadísticas y zonas anómalas en NumPy.
6. Generar el PNG coloreado y sus límites (D8). El archivo se guarda antes que el resultado: cuando la base dice `hecho`, el mapa ya existe.
7. Guardar `resultado_ndvi`, `zona_anomala` y el estado `hecho` en **una sola transacción**.

## Toma de trabajos
- `SELECT ... FOR UPDATE SKIP LOCKED LIMIT 1` sobre los pendientes: dos workers nunca toman el mismo trabajo.
- Al tomarlo: estado `en_proceso`, `iniciado_en = now()`, `intentos + 1`, y commit inmediato.
- Primero las solicitudes, que son rápidas y crean los análisis; después los análisis, del más antiguo al más nuevo.
- El número de intento identifica quién tiene el trabajo: un worker que lo perdió (se rescató, o borraron el lote) ya no puede escribir su resultado.

## Errores y reintentos
| Tipo | Ejemplos | Qué pasa |
|---|---|---|
| Transitorio | Red, cuota de Earth Engine, timeout | Vuelve a `pendiente` y el worker espera 30 segundos; a los 3 intentos pasa a `error` |
| Permanente | Geometría inválida, imagen inexistente o sin Cloud Score+ | Pasa a `error` directo, con el mensaje |

- **Rescate:** un trabajo `en_proceso` con `iniciado_en` de hace más de 30 minutos (el worker se cayó) vuelve a `pendiente`, o pasa a `error` si ya tuvo 3 intentos. Una imagen tarda unos 10 segundos (medido el 2026-12-25) y cada consulta a Earth Engine se corta a los 5 minutos: 30 minutos dejan margen de sobra.
- **Idempotencia:** volver a procesar una solicitud no duplica análisis (UNIQUE lote_id + fecha_imagen, con `ON CONFLICT`). Volver a pedir una fecha que terminó en `error` la pone otra vez en la cola.

## Antes del worker (Etapas 2 a 5)
Los mismos pasos se ejecutan desde scripts sobre los GeoJSON de `data/`. Las funciones del núcleo (máscara, NDVI, estadísticas, anomalías, PNG) se escriben de modo que el worker de la Etapa 7 las reutilice sin cambios.
