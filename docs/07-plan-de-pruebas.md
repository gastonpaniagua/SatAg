# 07 — Plan de pruebas manuales

Casos que necesitan Earth Engine en vivo o validación visual. Los ejecuta Gaston; Claude los revisa y los normaliza.

Formato: **CP-HUxx-nn** · Precondiciones · Pasos · Resultado esperado · Resultado real · Estado (Pasó / Falló / Pendiente) · Fecha.

Precondiciones comunes (Etapa 0): desde `processing`, con el venv activado, `EE_PROJECT` cargada y las credenciales de Earth Engine en el equipo.

## Etapa 0

### CP-HU01-01 — Medidas del lote real
- **Pasos:** `python src/inspeccionar_lote.py ../data/lote-arroyo-cabral-01.geojson`
- **Esperado:** "Archivo OK" con 25 vértices; superficie 87,64 ha (± 0,1); superficie interior ≈ 83,7 ha; centroide ≈ lat −32,5262, lon −63,4042.
- **Real:** —
- **Estado:** Pendiente · **Fecha:** —

### CP-HU02-01 — Búsqueda en un rango fijo
- **Pasos:** `python src/buscar_imagenes.py ../data/lote-arroyo-cabral-01.geojson --desde 2026-09-01 --hasta 2026-09-30`
- **Esperado:** 8 imágenes, todas del tile 20HMK, a las 14:21 UTC, del 02/09 al 30/09, con la aclaración de que la nubosidad es de la escena.
- **Real:** —
- **Estado:** Pendiente · **Fecha:** —

### CP-HU02-02 — Rango sin imágenes
- **Pasos:** el mismo comando con `--desde 2026-11-10 --hasta 2026-11-10`
- **Esperado:** "0 imágenes", sin error.
- **Real:** —
- **Estado:** Pendiente · **Fecha:** —

### CP-HU03-01 — Imagen en color real
- **Pasos:** `python src/ver_imagen.py ../data/lote-arroyo-cabral-01.geojson --fecha 2026-11-09`
- **Esperado:** Se genera `processing/output/arroyo-cabral-01_2026-11-09_rgb.png`; el borde amarillo coincide con los límites visibles del lote (la ruta al oeste y el casco excluido); no hay nubes sobre el lote; se informa el ID `20261109T140751_20261109T142026_T20HMK`.
- **Real:** —
- **Estado:** Pendiente · **Fecha:** —

### CP-HU03-02 — Fecha sin imagen
- **Pasos:** el mismo comando con `--fecha 2026-11-10`
- **Esperado:** Mensaje "No hay imagen Sentinel-2 del lote el 2026-11-10" y no se crea ningún PNG de esa fecha.
- **Real:** —
- **Estado:** Pendiente · **Fecha:** —
