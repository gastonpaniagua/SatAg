# 05 — Historias de usuario

Prioridad: Alta / Media / Baja. Tamaño: S / M / L. Estado: Pendiente / En curso / Hecha.
Los criterios de las etapas 3 en adelante se refinan al arrancar cada etapa.

## Resumen
| HU | Título | Prioridad | Tamaño | Etapa | Estado |
|---|---|---|---|---|---|
| HU-01 | Definir un lote como GeoJSON validado | Alta | M | 0 | Hecha |
| HU-02 | Buscar imágenes Sentinel-2 de un lote | Alta | S | 0 | Hecha |
| HU-03 | Ver el lote en color real | Media | S | 0 | Hecha |
| HU-04 | Calcular el NDVI de un lote en una fecha | Alta | M | 2 | Hecha |
| HU-05 | Estadísticas de NDVI del lote | Alta | S | 2 | Hecha |
| HU-06 | Mapa NDVI con leyenda | Alta | M | 2 | Hecha |
| HU-07 | Enmascarar nubes y sombras | Alta | L | 3 | Hecha |
| HU-08 | Porcentaje despejado del lote por imagen | Alta | S | 3 | Hecha |
| HU-09 | Descartar imágenes con poca superficie válida | Alta | S | 3 | Hecha |
| HU-10 | Detectar zonas anómalas | Alta | L | 4 | Hecha |
| HU-11 | Polígonos y superficie de las zonas | Alta | M | 4 | Hecha |
| HU-12 | Tamaño mínimo de zona | Media | S | 4 | Hecha |
| HU-13 | Serie temporal del NDVI | Alta | M | 5 | Hecha |
| HU-14 | Mapa de diferencias entre dos fechas | Media | M | 5 | Hecha |
| HU-15 | Registro e inicio de sesión | Alta | M | 6 | Hecha |
| HU-16 | Gestionar establecimientos | Alta | S | 6 | Hecha |
| HU-17 | Gestionar lotes con su polígono | Alta | M | 6 | Hecha |
| HU-18 | Pedir un análisis por rango de fechas | Alta | S | 7 | Hecha |
| HU-19 | Procesamiento de pedidos por el worker | Alta | L | 7 | Hecha |
| HU-20 | Sistema completo con Docker | Alta | M | 7 | Hecha |
| HU-21 | Ver los lotes en un mapa | Alta | M | 8 | Hecha |
| HU-22 | Dibujar un lote en el mapa | Alta | M | 8 | Hecha |
| HU-23 | Superponer NDVI y zonas en el mapa | Alta | M | 8 | Hecha |
| HU-24 | Gráfico de la serie temporal | Media | S | 8 | Hecha |
| HU-25 | Informe del lote | Alta | M | 9 | Hecha |
| HU-26 | Demo desplegada | Media | M | 9 | Hecha |

---

## Etapa 0 — Bases (funcionalidad de la Etapa 1)

### HU-01 — Definir un lote como GeoJSON validado
Como asesor, quiero cargar el polígono de un lote y que se valide, para analizar exactamente esa superficie.
- CA1: Acepta un FeatureCollection con un solo Polygon sin huecos y devuelve sus vértices.
- CA2: Rechaza un anillo que no está cerrado, con un mensaje que lo indica.
- CA3: Rechaza puntos fuera de Córdoba y sugiere que las coordenadas pueden estar invertidas ([longitud, latitud]).
- CA4: Rechaza un borde que se cruza a sí mismo, indicando qué lados se cruzan.
- CA5: Rechaza estructuras distintas: más de un Feature, una geometría que no es Polygon o un polígono con huecos.
- CA6: Informa la superficie (ha), el perímetro (m), el centroide y la superficie interior sin 10 m de borde, calculados por Earth Engine en forma geodésica.

**Cobertura (cerrada 2026-11-30):**
- CA1 a CA5: tests unitarios en `tests/test_lotes.py` (corren en la CI).
- CA6: test de integración `tests/test_lotes_ee.py` (solo local, con Earth Engine) y caso manual CP-HU01-01.
- Validador: no detecta lados superpuestos en línea recta (limitación documentada en el doc 00).

### HU-02 — Buscar imágenes Sentinel-2 de un lote
Como asesor, quiero ver qué imágenes hay de un lote en un período, para elegir cuáles analizar.
- CA1: Lista las imágenes de `COPERNICUS/S2_SR_HARMONIZED` que tocan el lote en el rango, ordenadas por fecha.
- CA2: Las fechas desde y hasta son inclusivas y en UTC. Sin fechas, el rango es de los últimos 90 días contados desde la fecha de referencia (parámetro, no el reloj dentro de la lógica).
- CA3: Por imagen muestra la fecha y hora UTC, el satélite, el tile, la nubosidad de la escena y el ID.
- CA4: Rechaza un "desde" posterior al "hasta".
- CA5: Si no hay imágenes, lo informa sin error.
- CA6: Aclara que la nubosidad informada es la de la escena, no la del lote.

**Cobertura (cerrada 2026-11-30):**
- CA2 a CA6: tests unitarios en `tests/test_buscar_imagenes.py`, con una respuesta real de Earth Engine guardada como fixture (corren en la CI).
- CA1, CA2 (fecha final inclusiva) y CA5 contra Earth Engine: `tests/test_buscar_imagenes_ee.py` (solo local) y casos manuales CP-HU02-01 y CP-HU02-02.

### HU-03 — Ver el lote en color real
Como asesor, quiero ver una imagen en color real del lote, para reconocerlo y controlar los resultados.
- CA1: Genera un PNG en color real (bandas B4, B3 y B2) del lote para la fecha indicada.
- CA2: Dibuja el borde del lote sobre la imagen.
- CA3: Incluye un margen de contexto configurable (300 m por defecto).
- CA4: Si no hay imagen esa fecha, lo avisa y no genera ningún archivo.
- CA5: Guarda el PNG en `processing/output/` con el nombre `{lote}_{fecha}_rgb.png`.
- CA6: Informa el ID de la imagen usada.

**Cobertura (cerrada 2026-11-30):**
- CA1 (bandas), CA3 y CA5: tests unitarios en `tests/test_ver_imagen.py` (corren en la CI).
- CA1 (PNG real), CA4 y CA6: `tests/test_ver_imagen_ee.py` (solo local).
- **CA2 (borde dibujado): solo caso manual CP-HU03-01.** Ningún test automático revisa el contenido de la imagen (la mutación del borde no fue detectada).
- Los colores naturales de la imagen se validan solo en CP-HU03-01.

## Etapa 2 — NDVI

### HU-04 — Calcular el NDVI de un lote en una fecha
Como asesor, quiero el NDVI del lote en una fecha, para ver el estado de la vegetación.
- CA1: NDVI = (B8 − B4) / (B8 + B4), con las bandas y la escala de reflectancia verificadas en el catálogo antes de usarlas.
- CA2: Solo se consideran los píxeles dentro del lote con el buffer interior de 10 m.
- CA3: Los valores quedan entre −1 y 1; los píxeles sin datos se excluyen y no se cuentan como cero.
- CA4: El cálculo se hace en la proyección nativa de la imagen a 10 m (proyección verificada leyendo la imagen).
- CA5: El resultado registra el ID de la imagen y su fecha y hora UTC.

**Cobertura (cerrada 2026-12-01):**
- CA1: bandas, escala y desplazamiento en `tests/test_sentinel2.py` (CI) y `tests/test_sentinel2_ee.py` (solo local); evidencia del desplazamiento en D18.
- CA2: interior con buffer de 10 m en `tests/test_ndvi_ee.py` (solo local) y caso manual CP-HU04-01.
- CA3: NaN para "sin dato" en `tests/test_ndvi.py` (CI); rango entre −1 y 1 y píxeles enmascarados en `tests/test_ndvi_ee.py` (solo local).
- CA4: ventana alineada a la grilla nativa en `tests/test_ndvi.py` (CI) y `tests/test_ndvi_ee.py` (solo local).
- CA5: ID y hora UTC en `tests/test_ndvi_ee.py` (solo local) y CP-HU04-01.

### HU-05 — Estadísticas de NDVI del lote
Como asesor, quiero un resumen numérico del NDVI, para comparar lotes y fechas.
- CA1: Informa la media, el desvío estándar y los percentiles 10, 50 y 90.
- CA2: Informa los píxeles totales y los válidos.
- CA3: Las estadísticas se calculan en funciones puras, testeadas con matrices fijas.
- CA4: Validación: en la imagen del 9/11/2026, el NDVI medio del lote (sin cultivo visible) es menor que el de un lote vecino con cultivo.

**Cobertura (cerrada 2026-12-01):**
- CA1 a CA3: tests unitarios en `tests/test_estadisticas.py` (CI), con los valores calculados a mano.
- CA4: `tests/test_estadisticas_ee.py` (solo local) con el lote vecino norte, y caso manual CP-HU05-01. Resultado real del 9/11/2026: media 0,183 (lote) contra 0,793 (vecino).
- Pendiente para la Etapa 3: el análisis corta si no hay píxeles válidos (función testeada), pero la llamada desde `analizar_ndvi` recién se puede probar con una imagen nublada real (HU-09).

### HU-06 — Mapa NDVI con leyenda
Como asesor, quiero un mapa del NDVI con colores, para ver dónde están las diferencias.
- CA1: Genera un PNG del NDVI del lote con una paleta de colores y una leyenda.
- CA2: La escala de colores es fija y documentada (no se reajusta en cada imagen), para que las fechas sean comparables.
- CA3: Los píxeles fuera del lote son transparentes; los del lote sin dato, grises, con su referencia en la leyenda.
- CA4: Se guardan los límites geográficos del PNG (para `imageOverlay`, D8).

**Cobertura (cerrada 2026-12-01):**
- CA1: PNG con leyenda en `tests/test_mapa.py` (CI) y caso manual CP-HU06-01.
- CA2: escala fija y paleta secuencial en `tests/test_mapa.py` (CI) y CP-HU06-02. Decisión en D19.
- CA3: transparencia fuera del lote, gris sin dato y su leyenda en `tests/test_mapa.py` (CI); leyenda de la web en `Resultados.test.tsx` e `Informe.test.tsx` (CI); CP-HU06-01 y 03, y CP-HU09-02 para el gris.
- CA4: formato de Leaflet y desvío en `tests/test_mapa.py` (CI); límites reales y desvío menor a 5 m en `tests/test_mapa_ee.py` (solo local); CP-HU06-03.
- **Solo manual (CP-HU06-01):** que los píxeles se vean nítidos, sin suavizar (la mutación del suavizado no fue detectada por tests automáticos).

## Etapa 3 — Nubes y sombras
### HU-07 — Enmascarar nubes y sombras
Como asesor, quiero que las nubes y sus sombras no entren en el análisis, para no confundirlas con problemas del cultivo.
- CA1: Usa Cloud Score+ (`GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED`), banda `cs_cdf`, vinculada por `system:index`. Un píxel es válido si `cs_cdf ≥ 0,60` (valor del ejemplo oficial; rango recomendado 0,50–0,65). Justificado en el doc 00.
- CA2: Los píxeles enmascarados quedan "sin dato": no cuentan en las estadísticas y se ven grises en el mapa.
- CA3: Si una imagen no tiene Cloud Score+, se informa y no se analiza sin máscara.
- CA4: Validación visual contra el RGB en tres fechas: despejada (09/11/2026), nublada (12/10/2026) y parcial (10/09/2026).
- CA5: Se compara con la máscara SCL (clases 3, 8, 9 y 10) en esas fechas y se documentan las diferencias.

**Cobertura (cerrada 2026-12-23):**
- CA1: banda y umbral en `tests/test_nubes.py` (CI). Decisión en D20.
- CA2: `tests/test_nubes_ee.py` (solo local) con fechas despejada, nublada y parcial; caso manual CP-HU09-02 para el gris en el mapa.
- CA3: `tests/test_nubes.py` (CI).
- CA4: casos manuales CP-HU07-02 a 04.
- CA5: comparación en `tests/test_comparar_mascaras.py` y `tests/test_nubes.py` (CI); valores reales en `tests/test_comparar_mascaras_ee.py` (solo local) y CP-HU07-01 a 03. Diferencias documentadas en D20.
- **Solo manual (CP-HU07-02):** que el magenta marque lo tapado y no lo despejado (la mutación del resaltado invertido no fue detectada por tests automáticos).
- Los casos manuales de la Etapa 3 los ejecutó Claude, por excepción autorizada por Gaston.

### HU-08 — Porcentaje despejado del lote por imagen
Como asesor, quiero saber qué parte de mi lote se ve en cada imagen, para elegir las fechas útiles.
- CA1: La búsqueda de imágenes informa, por imagen, el porcentaje del interior del lote despejado según Cloud Score+, además de la nubosidad de la escena.
- CA2: Se calcula para todo el listado con un único `getInfo()`.
- CA3: Validación con fechas reales: 29/11/2026 (escena 10,5 %, lote 0 % despejado) y 22/09/2026 (escena 92,3 %, lote 100 % despejado).

**Cobertura (cerrada 2026-12-23):**
- CA1: columna, `n/d` y nota en `tests/test_buscar_imagenes.py` (CI).
- CA2 y CA3: `tests/test_buscar_imagenes_ee.py` (solo local); CA3 también en CP-HU08-01.
- **Solo manual (CP-HU08-01):** que el comando pida y muestre la columna (la mutación no fue detectada por tests automáticos).

### HU-09 — Descartar imágenes con poca superficie válida
Como asesor, quiero que no se analicen imágenes con el lote casi tapado, para no sacar conclusiones de una parte chica del lote.
- CA1: Si el porcentaje válido del lote es menor al mínimo, el análisis no genera estadísticas ni mapa, e informa el porcentaje.
- CA2: El mínimo está justificado en el doc 00 (propuesta inicial: 80 %, a confirmar con datos en el paso).
- CA3: Con una imagen totalmente tapada (12/10/2026), el análisis corta con un mensaje claro.

**Cobertura (cerrada 2026-12-23):**
- CA1: corte, porcentaje y valor límite en `tests/test_analizar_ndvi.py` (CI); sin archivos con imágenes reales en `tests/test_analizar_ndvi_ee.py` (solo local) y CP-HU09-01 y 02.
- CA2: mínimo del 80 % justificado en D21.
- CA3: mensaje en `tests/test_analizar_ndvi.py` (CI); 12/10/2026 real en `tests/test_analizar_ndvi_ee.py` (solo local) y CP-HU09-01. Cubre también lo que había quedado pendiente en HU-05.

## Etapa 4 — Anomalías
### HU-10 — Detectar zonas anómalas
- CA1: El método y sus parámetros (por ejemplo, el desvío respecto de la mediana del lote) están justificados en el doc 00.
- CA2: Distingue zonas de NDVI bajo y de NDVI alto.
- CA3: El resultado muestra el aviso de que el NDVI no diagnostica la causa.

**Cobertura (cerrada 2026-12-23):**
- CA1: método y umbral justificados en D22; `tests/test_anomalias.py` (CI).
- CA2: detección en `tests/test_anomalias.py`, consola en `tests/test_analizar_ndvi.py` y contornos en `tests/test_mapa.py` (CI); valores reales en `tests/test_anomalias_ee.py` (solo local) y CP-HU10-01.
- CA3: aviso en la consola en `tests/test_analizar_ndvi.py` (CI) y en el GeoJSON en `tests/test_analizar_ndvi_ee.py` (solo local); CP-HU10-01.
- **Solo manual (CP-HU10-02):** que el comando dibuje las zonas en el mapa (la mutación no fue detectada por tests automáticos).

### HU-11 — Polígonos y superficie de las zonas
- CA1: Cada zona es un polígono, con su superficie en ha y su NDVI medio.

**Cobertura (cerrada 2026-12-23):**
- CA1: contorno, huecos, NDVI medio y GeoJSON en `tests/test_poligonos.py` (CI); superficie y ubicación reales en `tests/test_poligonos_ee.py` (solo local) y CP-HU11-01. Validez con PostGIS real, con zonas al azar y huecos, en `tests/test_worker_analisis.py` (CI).

### HU-12 — Tamaño mínimo de zona
- CA1: Las zonas menores al tamaño mínimo (justificado) se descartan.

**Cobertura (cerrada 2026-12-23):**
- CA1: agrupación, descarte y mínimo de 0,20 ha en `tests/test_zonas.py` (CI) y CP-HU12-01. Mínimo justificado en D23.

## Etapa 5 — Análisis temporal
### HU-13 — Serie temporal del NDVI
- CA1: Muestra el NDVI medio del lote por fecha, solo con imágenes válidas.

**Cobertura (cerrada 2026-12-23):**
- CA1: selección de imágenes válidas, tabla y CSV en `tests/test_serie.py` y `tests/test_ver_serie.py` (CI); valores reales en `tests/test_serie_ee.py` y `tests/test_ver_serie_ee.py` (solo local), CP-HU13-01 y CP-HU13-02. Las marcas de imágenes descartadas en el gráfico se controlan solo en CP-HU13-02. Cálculo en Earth Engine: D24.

### HU-14 — Mapa de diferencias entre dos fechas
- CA1: Genera un mapa de la diferencia de NDVI entre dos fechas válidas, con una escala divergente.

**Cobertura (cerrada 2026-12-23):**
- CA1: resta, fechas válidas, superficie en común y colores en `tests/test_diferencia.py`, `tests/test_comparar_fechas.py` y `tests/test_mapa.py` (CI); datos reales en `tests/test_diferencia_ee.py` y `tests/test_comparar_fechas_ee.py` (solo local), CP-HU14-01 y CP-HU14-02. Escala justificada en D25.

## Etapa 6 — Backend
### HU-15 — Registro e inicio de sesión
- CA1: Un usuario se registra y entra con email y contraseña (hash seguro).

**Cobertura (cerrada 2026-12-23):**
- CA1: registro, hash bcrypt, errores y mensaje único de credenciales en `backend/src/test/java/com/satag/backend/usuario/RegistroYSesionTests.java`; cookies y token CSRF con servidor real en `SesionPorHttpTests.java` (CI); CP-HU15-01. Sesión con cookie: D26.

### HU-16 — Gestionar establecimientos
- CA1: Alta, listado, edición y baja de los propios establecimientos.
- CA2: Un usuario no puede ver ni modificar los de otro (probado contra PostGIS real).

**Cobertura (cerrada 2026-12-23):**
- CA1 y CA2: `backend/src/test/java/com/satag/backend/establecimiento/EstablecimientosTests.java` y restricciones en `EsquemaTests.java` (CI, PostGIS real); CP-HU16-01.

### HU-17 — Gestionar lotes con su polígono
- CA1: Alta de un lote con su polígono, que se valida en la base (`ST_IsValid`).
- CA2: La superficie se calcula con `geography`.

**Cobertura (cerrada 2026-12-23):**
- CA1 y CA2: `backend/src/test/java/com/satag/backend/lote/LotesTests.java` y restricciones en `EsquemaTests.java` (CI, PostGIS real); CP-HU17-01. Incluye el aislamiento entre usuarios. SQL directo: D28.

## Etapa 7 — Integración
### HU-18 — Pedir un análisis por rango de fechas
- CA1: Crea una `solicitud_analisis` en estado `pendiente` (doc 04).

**Cobertura (cerrada 2026-12-25):**
- CA1: rango, avance y aislamiento entre usuarios en `backend/src/test/java/com/satag/backend/analisis/SolicitudesTests.java` y `SolicitudPedidoTests.java`; restricciones en `EsquemaAnalisisTests.java` (CI, PostGIS real); CP-HU18-01 y CP-HU18-02.

### HU-19 — Procesamiento de pedidos por el worker
- CA1: Toma trabajos con `SKIP LOCKED`, con reintentos y rescate según el doc 04.
- CA2: Guarda el resultado en una sola transacción.
- CA3: La API entrega los análisis de un lote, con sus estadísticas, zonas y mapa.

**Cobertura (cerrada 2026-12-25):**
- CA1: dos conexiones a la vez, reintentos y rescate en `tests/test_worker.py` (CI, PostGIS real); CP-HU19-01 y CP-HU19-02.
- CA2: `tests/test_worker_analisis.py` (CI, PostGIS real) y CP-HU19-03.
- CA3: `backend/src/test/java/com/satag/backend/analisis/ResultadosTests.java` (CI, PostGIS real), con el aislamiento entre usuarios, y CP-HU19-03.

### HU-20 — Sistema completo con Docker
- CA1: `docker compose up` levanta la base, el backend y el worker.
- CA2: El worker usa una cuenta de servicio cuya clave no está en el repositorio.

**Cobertura (cerrada 2026-12-25):**
- CA1: la CI construye las imágenes y levanta la base y la API; el sistema completo, con el worker, en CP-HU20-01 (la CI no tiene clave de Earth Engine).
- CA2: lectura de la clave en `tests/test_conexion.py` (CI) y CP-HU20-02.

## Etapa 8 — Frontend
### HU-21 — Ver los lotes en un mapa
- CA1: Muestra los lotes de un establecimiento con su nombre y superficie.
- CA2: Al elegir un lote, el mapa se centra en él.

**Cobertura (cerrada 2026-12-25):**
- CA1 y CA2: `frontend/src/Establecimientos.test.tsx` (CI) y CP-HU21-01.

### HU-22 — Dibujar un lote en el mapa
- CA1: Un lote se dibuja, se edita y se borra desde el mapa.
- CA2: Si el polígono no es válido, explica por qué.
- CA3: Avisa antes de una acción que borra análisis.

**Cobertura (cerrada 2026-12-25):**
- CA1: `frontend/src/EdicionLotes.test.tsx` (CI) y CP-HU22-01.
- CA2: el mismo archivo, que comprueba que se muestra el motivo, y CP-HU22-02.
- CA3: el mismo archivo y CP-HU22-03.

### HU-23 — Superponer NDVI y zonas en el mapa
- CA1: Al elegir una fecha se ven el NDVI, su leyenda, las zonas y las estadísticas.
- CA2: Incluye el aviso de que el NDVI no diagnostica y la atribución a Copernicus.

**Cobertura (cerrada 2026-12-25):**
- CA1: `frontend/src/Resultados.test.tsx` (CI) y CP-HU23-01.
- CA2: el mismo archivo y CP-HU23-02.

### HU-24 — Gráfico de la serie temporal
- CA1: Muestra el NDVI medio por fecha, solo con imágenes válidas.
- CA2: Al elegir un punto, el mapa muestra esa fecha.

**Cobertura (cerrada 2026-12-25):**
- CA1: `frontend/src/GraficoNdvi.test.tsx` y `Resultados.test.tsx` (CI), y CP-HU24-01.
- CA2: `Resultados.test.tsx` (CI) y CP-HU24-01.

## Etapa 9 — Informes y cierre
### HU-25 — Informe del lote
- CA1: Incluye estadísticas, mapas, fechas, IDs de imagen, el aviso de que el NDVI no diagnostica y la atribución a Copernicus.

**Cobertura (cerrada 2026-12-26):**
- CA1: `frontend/src/Informe.test.tsx` (CI), CP-HU25-01 y CP-HU25-02 (en PDF).

### HU-26 — Demo desplegada
- CA1: La demo queda accesible con hosting gratuito.

**Cobertura (cerrada 2026-12-28):**
- CA1: CP-HU26-01, CP-HU26-02 y CP-HU26-03, sobre la demo publicada. El límite de intentos detrás de Render también lo cubre `backend/src/test/java/com/satag/backend/usuario/LimiteEnRenderTests.java` (CI).

---

## Para después (fuera de la v1)
| Idea | Por qué queda afuera |
|---|---|
| Otros índices (NDRE, EVI, NDWI) | El NDVI alcanza para el objetivo de la v1 |
| Zonas de manejo y prescripción variable | Requiere validación agronómica y datos de campo |
| Alertas automáticas | Requiere procesamiento programado y notificaciones |
| Radar Sentinel-1 (ve a través de nubes) | Otra técnica de procesamiento completa |
| Importar SHP o KML | El dibujo en el mapa y el GeoJSON cubren la v1 |
| Rendimiento de cosecha y clima | Otras fuentes de datos |
| Organizaciones y roles avanzados | Un usuario por cuenta alcanza para la v1 |
| App móvil | La web alcanza para la v1 |
| Uso comercial de Earth Engine | Requiere un plan pago (doc 02) |
