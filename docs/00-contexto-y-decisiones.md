# 00 — Contexto y decisiones

## Contexto
SatAg es un sistema de monitoreo agrícola que usa imágenes Sentinel-2 procesadas con Google Earth Engine para analizar lotes de Córdoba, Argentina, mediante NDVI. Es un proyecto de portfolio: se prioriza que sea técnicamente correcto, que use datos reales y que sus resultados estén validados.

## Alcance de la v1
- Lotes definidos por polígonos, agrupados en establecimientos.
- NDVI por fecha, con máscara de nubes y sombras.
- Detección de zonas anómalas dentro del lote.
- Evolución temporal del NDVI.
- API REST (Spring Boot + PostGIS), interfaz con mapa (React + Leaflet) e informe del lote.

Lo que queda fuera está en la tabla "Para después" del doc 05.

## Arquitectura

    React + Leaflet  ──HTTP──▶  Spring Boot  ──SQL──▶  PostgreSQL + PostGIS
                                                           ▲
                                     pedidos y resultados  │
                                                           ▼
                                  Worker Python ──▶ Google Earth Engine

## Decisiones

| # | Decisión | Por qué | Alternativas descartadas |
|---|---|---|---|
| D1 | El procesamiento es un **worker Python** que toma pedidos de análisis de PostGIS (`FOR UPDATE SKIP LOCKED`) y escribe los resultados ahí. | La base es el contrato entre Java y Python. No suma frameworks y los análisis largos no bloquean la API. | Python como servicio HTTP (FastAPI); Java llamando a la API REST de Earth Engine. |
| D2 | Autenticación: credenciales de usuario (`earthengine authenticate`) en desarrollo; **cuenta de servicio** cuando el worker corra en Docker. La clave se monta como secreto, con su ruta en `.env.example`. | Lo mínimo necesario en cada etapa. Ninguna credencial va al repositorio. | Cuenta de servicio desde el principio. |
| D3 | Colección `COPERNICUS/S2_SR_HARMONIZED` (nivel 2A, armonizada). | Ya tiene la corrección atmosférica, y la armonización corrige el desplazamiento de +1000 que ESA agregó desde enero de 2022. | Nivel 1C (reflectancia en el tope de la atmósfera). |
| D4 | Máscara de nubes y sombras con **Cloud Score+**, validada contra la banda SCL. | Es la recomendada por Google y puntúa nubes y sombras juntas. El umbral y las clases de SCL se verifican en la Etapa 3 contra la documentación y contra imágenes RGB. | Solo SCL; s2cloudless. |
| D5 | Coordenadas: se **guardan en EPSG:4326**; las **superficies se miden geodésicas** (PostGIS `geography` / Earth Engine geodésico); los **píxeles se analizan en la proyección nativa** de la imagen. | 4326 es lo que usan GeoJSON y Leaflet. Medir y analizar en el sistema correcto evita errores de superficie y remuestreos. La proyección nativa del tile 20HMK es **EPSG:32720 (UTM 20 Sur)**, verificada el 2026-11-30 leyendo las bandas B4 y B8. | Guardar en UTM. |
| D6 | La máscara y el NDVI se calculan en **Earth Engine**; las estadísticas y las anomalías, en **NumPy local**. | Un lote son unos 8.400 píxeles. La lógica central queda en funciones puras que se testean sin conexión. | Todo en Earth Engine. |
| D7 | Tests: **pytest** con fixtures (unitarios, sin Earth Engine) + marca `ee` para integración (se saltean sin `EE_PROJECT`). En Java, Testcontainers con PostGIS real. | Tests rápidos y deterministas. Lo que necesita Earth Engine se prueba aparte o en casos manuales. | Mockear Earth Engine. |
| D8 | El mapa NDVI llega al front como **PNG coloreado + límites geográficos**, que Leaflet muestra con `imageOverlay`. | No vence, no requiere credenciales en el navegador y queda como registro del análisis. | Tiles de Earth Engine (`getMapId`), que vencen. |
| D9 | CI con **GitHub Actions**: pytest (unitarios) ahora; Maven + Testcontainers cuando exista el backend. | La CI no tiene credenciales de Earth Engine, así que los tests `ee` corren en local o se cubren con casos manuales. | — |
| D10 | Python 3.13 en `processing/.venv`. | Las librerías con GDAL tardan meses en salir para cada Python nuevo. | Python 3.15 del sistema. |
| D11 | Dependencias mínimas y fijadas: `requirements.txt` (directas, versión exacta) y `requirements-dev.txt` (pytest). | Archivos legibles. Cada librería entra cuando una etapa la necesita, con confirmación. | `pip freeze` completo. |
| D12 | Configuración por variables de entorno (`EE_PROJECT`, y más adelante las de la base), documentadas en `.env.example`. | Mismo criterio que `application.properties` en Spring. | Valores en el código. |
| D13 | Hasta que exista el backend, los lotes son GeoJSON en `data/` (raíz). | El mismo formato sirve en Earth Engine, PostGIS y Leaflet. | — |
| D14 | Validación local del lote (estructura, anillo cerrado, dentro de Córdoba, sin cruces) antes de llamar a Earth Engine. | Errores claros e instantáneos, sin sumar Shapely. | Shapely. |
| D15 | Geometrías geodésicas en Earth Engine. | Es lo correcto con coordenadas en grados. | Planas. |
| D16 | Un solo `getInfo()` por consulta, agrupando valores en `ee.Dictionary`. | Menos viajes al servidor, menos latencia y menos cuota. | — |
| D17 | Los resultados generados van a `processing/output/` (fuera de git); las imágenes para documentar, a `docs/img/`. | Se pueden regenerar con un comando. | — |
| D18 | NDVI = (B8 − B4) / (B8 + B4), con B4 (rojo, 665 nm) y B8 (NIR, ~833 nm), las dos de 10 m y en la misma grilla. Reflectancia = valor × 0,0001. **No se resta `BOA_ADD_OFFSET`**: la colección armonizada ya lo aplica. | Verificado el 2026-11-30: en el lote, `COPERNICUS/S2_SR` menos `S2_SR_HARMONIZED` da exactamente 1000 en todos los píxeles. Restar el offset otra vez desplazaría todo el NDVI. | B8A como NIR (20 m: pierde resolución). |
| D19 | Mapa NDVI con **escala fija de 0 a 1** y paleta secuencial **Greens** (un tono, de claro a oscuro); fuera del lote o sin dato, transparente. Dos salidas: PNG con leyenda (para leer) y overlay de 1 píxel por píxel + límites `[[sur, oeste], [norte, este]]` en EPSG:4326 (para Leaflet). | La escala fija hace comparables las fechas y los lotes. Una paleta de un solo tono es legible para personas daltónicas. La caja lat/lon se aparta de la grilla UTM unos 4 m (medido el 2026-11-30 en dos lotes: menos de medio píxel), y el desvío queda guardado en el JSON. | Escala auto-estirada a cada imagen; paleta rojo-amarillo-verde o arcoíris; tiles de Earth Engine (ver D8). |
| D20 | Máscara de nubes y sombras con **Cloud Score+**, banda `cs_cdf`, vinculada por `system:index`: un píxel es válido si `cs_cdf ≥ 0,60`. Si Cloud Score+ no tiene dato para un píxel, el píxel no se usa; si no existe para la imagen, la imagen no se analiza. | 0,60 es el valor del ejemplo oficial (rango recomendado 0,50–0,65), **confirmado el 2026-12-01 con validación visual** contra imágenes RGB: el 10/09 la máscara cubre las nubes sueltas y deja libre la zona limpia (con 0,50 entraría neblina de los bordes; con 0,65 se pierde lote limpio). Sensibilidad en el 10/09: 75,4 % / 51,8 % / 31,1 % del lote despejado con 0,50 / 0,60 / 0,65. Detecta nubes y sombras en una sola banda de 10 m, en la misma grilla que el NDVI. | **SCL** (clases 3, 8, 9 y 10; 20 m): se equivoca en los dos sentidos. El 10/09 marca como nube todo el lote (0,01 % despejado) cuando la foto muestra nubes sueltas, y el 15/10 deja un 40,6 % "despejado" que en la foto es nube rota y sombra. s2cloudless; nubosidad de la escena (engaña: 22/09 escena 92 % y lote 100 % despejado; 29/11 escena 10,5 % y lote 0 %). |
| D21 | Una imagen se analiza solo si **al menos el 80 %** del interior del lote está sin nubes ni sombras (D20). Si no, el análisis no genera estadísticas ni mapa, e informa el porcentaje. | Con menos superficie, las estadísticas describen solo una parte del lote y las zonas tapadas no se pueden comparar (necesario para las anomalías, Etapa 4); además, cuantas más nubes, más bordes neblinosos quedan dentro del lote. Datos del 2026-12-01 (23 imágenes, sep–nov): 10 al 100 %, 11 al 0 %, y solo dos parciales: 10/09 (51,8 %, descartada; NDVI por debajo de lo esperable) y 05/10 (88,8 %, analizada; NDVI coherente con las fechas vecinas). 80 % es un punto de partida a revisar con más lotes: no hay un valor oficial. | Sin mínimo (solo descartar el 0 %); 50 %; 95 % (descartaría el 05/10, que da resultados coherentes). |
| D22 | Un píxel es anómalo si su NDVI se aparta **más de 0,10** de la **mediana del lote** en esa imagen: por debajo es una zona de NDVI bajo; por encima, de NDVI alto. Se calcula sobre el interior del lote, sin nubes ni sombras. | La mediana casi no se mueve por unos pocos píxeles extremos. Un umbral fijo en unidades de NDVI se entiende y se compara entre fechas y lotes. Medido el 2026-12-23 en 9 combinaciones de lote y fecha: el 25/09 marca el 1,5 % de un lote parejo, y el 02/09 encuentra en el vecino una zona baja de 8,32 ha. 0,10 es un punto de partida a revisar con más lotes: no hay un valor oficial, y no indica la causa. | **3 × MAD** (se adapta a la variación de cada lote): en un lote parejo marca diferencias mínimas (8,5 % el 25/09) y en uno desparejo sube el umbral y reduce la zona de 8,32 a 0,87 ha. ± 0,15 (deja afuera parte de las diferencias). Media y desvío (los propios extremos los corren). |
| D23 | Una zona anómala es un grupo de píxeles del mismo tipo (bajo o alto) que **comparten un lado**, de **al menos 0,20 ha** (20 píxeles). Los grupos menores se descartan. | Medido el 2026-12-23 en 9 combinaciones de lote y fecha: sin mínimo hay 116 zonas, casi todas píxeles sueltos en los bordes; con 0,20 ha quedan 17, y se conservan las que se repiten entre fechas. Unir solo por los lados hace que cada zona sea un único polígono válido. 0,20 ha es un punto de partida a revisar con más lotes: no hay un valor oficial. | 0,10 ha (22 zonas: entran restos de borde); 0,30 ha (15: pierde el 05/10 una zona que se repite en otras fechas); 0,50 ha (8: pierde la zona de 0,43 ha del vecino). Unir también por las esquinas (polígonos que se tocan en un punto). |
| D24 | El NDVI medio de la **serie temporal** se calcula en **Earth Engine**, en un solo pedido, con los mismos píxeles y la misma máscara que el análisis de una fecha. Es una excepción a la D6. | Bajar los píxeles de cada fecha serían varios viajes por imagen. Verificado el 2026-12-23 en 4 fechas: mismos píxeles y diferencia 0 en el NDVI medio. | Bajar cada imagen y calcular en NumPy. |

## Limitaciones conocidas
- El validador acepta solo lotes dentro de Córdoba y no detecta lados superpuestos en línea recta.
- La máscara de nubes no es perfecta: el 05/10/2026 quedan sombras tenues sin enmascarar y una franja de 0,46 ha con NDVI más alto que no aparece el 25/09 ni el 01/11 (probable artefacto de la imagen). Pueden dar falsas anomalías: conviene confirmar una zona con otra fecha.
