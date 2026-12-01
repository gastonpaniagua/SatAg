# 07 — Plan de pruebas manuales

Casos que necesitan Earth Engine en vivo o validación visual. Los ejecuta Gaston; Claude los revisa y los normaliza.

Formato: **CP-HUxx-nn** · Cubre · Precondiciones · Pasos · Resultado esperado · Resultado real · Estado (Pasó / Falló / Pendiente) · Fecha.

## Etapa 0

**Precondiciones comunes:** terminal en `C:\Users\gasto\Desktop\SatAg\processing`, venv activado (`.\.venv\Scripts\Activate.ps1`), `EE_PROJECT` cargada y credenciales de Earth Engine en el equipo.

### CP-HU01-01 — Medidas del lote real
- **Cubre:** HU-01 CA1 (lote real válido) y CA6 (medidas en Earth Engine).
- **Pasos:** `python -m satag.inspeccionar_lote ..\data\lote-arroyo-cabral-01.geojson`
- **Esperado:** "Archivo OK" con 25 vértices; superficie 87,64 ha (± 0,1); perímetro ≈ 3945 m; centroide ≈ lat −32,5262, lon −63,4042; superficie interior ≈ 83,7 ha.
- **Real:** Coincide con lo esperado (ejecutado por Gaston).
- **Estado:** Pasó · **Fecha:** 2026-11-30

### CP-HU02-01 — Búsqueda en un rango fijo
- **Cubre:** HU-02 CA1, CA2 (fecha final inclusiva), CA3 y CA6.
- **Pasos:** `python -m satag.buscar_imagenes ..\data\lote-arroyo-cabral-01.geojson --desde 2026-09-01 --hasta 2026-09-30`
- **Esperado:** "2026-09-01 a 2026-09-30 (UTC) | 8 imágenes"; tabla con fecha y hora UTC, satélite, tile, nubosidad e ID; todas del tile 20HMK a las 14:21; la primera del 02/09 y la última del 30/09; al final, la aclaración de que la nubosidad es de la escena.
- **Real:** Coincide con lo esperado (ejecutado por Gaston).
- **Estado:** Pasó · **Fecha:** 2026-11-30

### CP-HU02-02 — Rango sin imágenes
- **Cubre:** HU-02 CA5.
- **Pasos:** `python -m satag.buscar_imagenes ..\data\lote-arroyo-cabral-01.geojson --desde 2026-11-10 --hasta 2026-11-10`
- **Esperado:** "0 imágenes", sin tabla y sin error.
- **Real:** Coincide con lo esperado (ejecutado por Gaston).
- **Estado:** Pasó · **Fecha:** 2026-11-30

### CP-HU03-01 — Imagen en color real
- **Cubre:** HU-03 CA1, **CA2 (único control: no tiene test automático)**, CA3, CA5 y CA6.
- **Pasos:**
  1. `python -m satag.ver_imagen ..\data\lote-arroyo-cabral-01.geojson --fecha 2026-11-09`
  2. Abrir `processing\output\arroyo-cabral-01_2026-11-09_rgb.png`.
- **Esperado:**
  - La consola informa el ID `20261109T140751_20261109T142026_T20HMK` y la ruta del archivo.
  - La imagen tiene colores naturales (lotes verdes y marrones, ruta gris), no tonos azulados ni rojizos.
  - Hay un **borde amarillo** que sigue los límites visibles del lote: la ruta al oeste, el entrante del casco arriba a la izquierda y el lindero curvo del sudeste.
  - Se ve contexto alrededor del lote (lotes vecinos y la ruta).
  - No hay nubes sobre el lote.
- **Real:** Coincide con lo esperado (ejecutado por Gaston).
- **Estado:** Pasó · **Fecha:** 2026-11-30

### CP-HU03-02 — Fecha sin imagen
- **Cubre:** HU-03 CA4.
- **Pasos:**
  1. `python -m satag.ver_imagen ..\data\lote-arroyo-cabral-01.geojson --fecha 2026-11-10`
  2. Revisar la carpeta `processing\output`.
- **Esperado:** el mensaje "No hay imagen Sentinel-2 del lote el 2026-11-10…" y **ningún** archivo `arroyo-cabral-01_2026-11-10_rgb.png` en `output`. El PNG del 9/11 generado en CP-HU03-01 puede seguir ahí: es lo esperado y este comando no lo modifica.
- **Real:** Aparece el mensaje esperado. En `output` solo está el PNG del 9/11 (del caso anterior); no se creó ninguno del 10/11. La primera ejecución se marcó "No pasó" por una redacción ambigua del caso (no aclaraba que el PNG del 9/11 seguiría ahí); se reprodujo el 2026-11-30 comparando la carpeta antes y después, y se aclaró el resultado esperado.
- **Estado:** Pasó · **Fecha:** 2026-11-30

## Etapa 2

**Precondiciones comunes:** las mismas de la Etapa 0 (terminal en `processing`, venv activado, `EE_PROJECT` cargada).
**Paso 0 (una sola vez, antes de empezar):** borrar los resultados de NDVI anteriores para que cada caso genere los suyos:
`Remove-Item output\*_ndvi*`

### CP-HU04-01 — NDVI y estadísticas del lote real
- **Cubre:** HU-04 CA2 y CA5; HU-05 CA1 y CA2.
- **Pasos:** `python -m satag.analizar_ndvi ..\data\lote-arroyo-cabral-01.geojson --fecha 2026-11-09`
- **Esperado:**
  - "Imagen: 20261109T140751_20261109T142026_T20HMK | 2026-11-09 14:21 UTC".
  - "Píxeles del lote: 8361 | válidos: 8361 (100.0 %)".
  - NDVI: media ≈ 0,183; desvío ≈ 0,027; p10 ≈ 0,171; p50 ≈ 0,179; p90 ≈ 0,192.
  - Las rutas de los 3 archivos generados y, al final, el aviso de que el NDVI no diagnostica.
- **Real:** Coincide con lo esperado (ejecutado por Gaston).
- **Estado:** Pasó · **Fecha:** 2026-12-01

### CP-HU04-02 — Fecha sin imagen
- **Cubre:** HU-04 (fecha sin imagen).
- **Pasos:**
  1. `python -m satag.analizar_ndvi ..\data\lote-arroyo-cabral-01.geojson --fecha 2026-11-10`
  2. `Get-ChildItem output\*2026-11-10*`
- **Esperado:** el mensaje "No hay imagen Sentinel-2 del lote el 2026-11-10." y el segundo comando no lista ningún archivo. Los archivos del 9/11 del caso anterior siguen en `output`: es lo esperado.
- **Real:** Coincide con lo esperado (ejecutado por Gaston).
- **Estado:** Pasó · **Fecha:** 2026-12-01

### CP-HU05-01 — Validación con el lote vecino con cultivo
- **Cubre:** HU-05 CA4.
- **Pasos:** `python -m satag.analizar_ndvi ..\data\lote-arroyo-cabral-vecino-norte.geojson --fecha 2026-11-09`
- **Esperado:** misma imagen que CP-HU04-01; "Píxeles del lote: 6132 | válidos: 6132 (100.0 %)"; NDVI media ≈ 0,793 y p10 ≈ 0,768. O sea: la media del vecino es **mayor** que la del lote propio (0,183) y su p10 es **mayor** que el p90 del lote propio (0,192).
- **Real:** Coincide con lo esperado (ejecutado por Gaston).
- **Estado:** Pasó · **Fecha:** 2026-12-01

### CP-HU06-01 — Mapa con leyenda (revisión visual)
- **Cubre:** HU-06 CA1, CA2 y CA3. **Único control** de que los píxeles no se suavizan y de la lectura visual del mapa.
- **Pasos:** abrir `output\arroyo-cabral-01_2026-11-09_ndvi.png` y, al lado, `output\arroyo-cabral-01_2026-11-09_rgb.png` (Etapa 0).
- **Esperado:**
  - Título con el nombre del lote, la fecha y hora UTC y el ID de la imagen; atribución a Copernicus abajo.
  - Barra de colores titulada "NDVI", de 0 (blanco) a 1 (verde oscuro).
  - El lote casi blanco-verdoso y parejo (NDVI ≈ 0,18); fuera del lote, fondo blanco sin colores.
  - **Cuadraditos nítidos** de 10 m en los bordes, sin bordes difuminados.
  - La forma coincide con el borde amarillo de la imagen RGB, incluido el entrante del casco. Cerca del casco se ve un manchón más verde.
- **Real:** Coincide con lo esperado (ejecutado por Gaston).
- **Estado:** Pasó · **Fecha:** 2026-12-01

### CP-HU06-02 — Escala fija entre lotes
- **Cubre:** HU-06 CA2.
- **Pasos:** abrir `output\arroyo-cabral-vecino-norte_2026-11-09_ndvi.png` junto al mapa del caso anterior.
- **Esperado:** la barra de colores va de 0 a 1 en los dos mapas (no se reajusta); el vecino se ve verde oscuro y el lote propio casi blanco.
- **Real:** Coincide con lo esperado (ejecutado por Gaston).
- **Estado:** Pasó · **Fecha:** 2026-12-01

### CP-HU06-03 — Overlay y límites para Leaflet
- **Cubre:** HU-06 CA3 y CA4.
- **Pasos:**
  1. Abrir `output\arroyo-cabral-01_2026-11-09_ndvi_overlay.png`.
  2. `Get-Content output\arroyo-cabral-01_2026-11-09_ndvi_overlay.json`
- **Esperado:**
  - El overlay es una imagen chica (112 × 110 píxeles), sin leyenda ni título, con fondo transparente fuera del lote (según el visor, se ve a cuadros, negro o blanco).
  - El JSON tiene `"crs": "EPSG:4326"`, `leaflet_bounds` ≈ [[−32,53113, −63,41019], [−32,52117, −63,39822]] (primero sur y oeste, después norte y este) y `desvio_max_m` ≈ 4,24.
- **Real:** Coincide con lo esperado (ejecutado por Gaston).
- **Estado:** Pasó · **Fecha:** 2026-12-01
