# Decisiones técnicas

Registro de las decisiones del proyecto: qué se eligió, por qué y qué se dejó de lado.

## Etapa 1: Entorno y primera imagen Sentinel-2 (cerrada 2026-11-30)

### D1. Python 3.13 en un entorno virtual
- **Decisión:** usar Python 3.13 en `processing/.venv`, aunque el sistema tiene 3.15.
- **Por qué:** las librerías geoespaciales con código compilado (Rasterio, GeoPandas, que dependen de GDAL) tardan meses en publicar versiones para cada Python nuevo. 3.13 evita bloqueos en las próximas etapas.
- **Costo:** dos versiones de Python instaladas; se elige con `py -V:3.13`.

### D2. Dependencias mínimas y fijadas
- **Decisión:** `requirements.txt` lista solo las dependencias directas, con su versión exacta (hoy, `earthengine-api==1.7.53`).
- **Por qué:** archivo legible y mantenible a mano. Las librerías se suman solo cuando una etapa las necesita.
- **Costo:** las dependencias transitivas pueden variar entre instalaciones. Si hace falta reproducibilidad total (por ejemplo, con Docker), se genera un lock completo.

### D3. Project ID por variable de entorno
- **Decisión:** el ID del proyecto de Google Cloud se lee de `EE_PROJECT`, no está en el código.
- **Por qué:** mismo criterio que `application.properties` en Spring: la configuración de cada entorno queda fuera del repositorio. Las credenciales (`earthengine authenticate`) se guardan en el perfil del usuario, fuera del repo.

### D4. Lotes como GeoJSON en `data/`
- **Decisión:** cada lote es un archivo GeoJSON (EPSG:4326, orden [longitud, latitud]) en `data/`, en la raíz y no dentro de `processing/`.
- **Por qué:** GeoJSON es el formato que leen Earth Engine, GeoPandas, PostGIS y Leaflet, así que el mismo archivo sirve en todas las capas. Va en la raíz porque el backend también lo va a usar.
- **Pendiente:** cuando exista el backend, los lotes van a vivir en PostGIS y estos archivos van a quedar como datos de ejemplo.

### D5. Validación local antes de llamar a Earth Engine
- **Decisión:** `lotes.py` valida la estructura, el anillo cerrado, que los puntos estén dentro de Córdoba (detecta coordenadas invertidas) y que el borde no se cruce, sin conexión.
- **Por qué:** los errores de formato se detectan al instante y con un mensaje claro, en lugar de un error genérico del servidor.
- **Alternativa descartada:** Shapely. La detección de cruces con el test de orientación son unas pocas líneas para polígonos de decenas de vértices, y evita una dependencia.

### D6. Colección `COPERNICUS/S2_SR_HARMONIZED`
- **Decisión:** usar el nivel 2A (reflectancia de superficie) en su versión armonizada.
- **Por qué:** el nivel 2A ya tiene la corrección atmosférica, que es lo adecuado para calcular índices como el NDVI. La versión armonizada corrige el desplazamiento de +1000 que ESA agregó desde enero de 2022, lo que permite comparar imágenes de antes y después de esa fecha.
- **Alternativa descartada:** el nivel 1C (reflectancia en el tope de la atmósfera), porque incluye el efecto de la atmósfera.

### D7. Geometrías geodésicas
- **Decisión:** `ee.Geometry.Polygon(..., geodesic=True)`.
- **Por qué:** con coordenadas en grados, los lados siguen la curvatura de la Tierra y las áreas se calculan correctamente. A escala de un lote la diferencia es mínima, pero es el criterio correcto.

### D8. Un solo `getInfo()` por consulta
- **Decisión:** cuando se necesitan varios valores, se agrupan en un `ee.Dictionary` y se piden juntos.
- **Por qué:** cada `getInfo()` es un viaje de ida y vuelta al servidor. Agrupar reduce la latencia y el uso de la cuota.

### D9. Resultados generados fuera de git
- **Decisión:** las imágenes generadas van a `processing/output/`, que está en el `.gitignore`.
- **Por qué:** son pesadas y se pueden regenerar con un comando. En el repositorio va el código que las produce.
- **Excepción:** las imágenes elegidas para documentar van en `docs/img/`.

### Limitaciones conocidas al cierre
- La nubosidad que se informa (`CLOUDY_PIXEL_PERCENTAGE`) es de toda la escena (~110 × 110 km), no del lote. El filtrado por píxel está pendiente.
- En la imagen del 9/11/2026 el lote se ve sin cultivo (barbecho o siembra reciente). Para analizar anomalías en el cultivo hacen falta fechas con el cultivo desarrollado.
- La visualización es un PNG estático. El mapa interactivo está pendiente.
