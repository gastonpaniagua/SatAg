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
