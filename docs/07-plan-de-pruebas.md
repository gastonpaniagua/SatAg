# 07 — Plan de pruebas manuales

Casos que necesitan Earth Engine en vivo o validación visual. Los ejecuta Gaston; Claude los revisa y los normaliza. **Excepción:** desde la Etapa 3 (2026-12-23) los ejecuta Claude, a pedido de Gaston y hasta que él avise.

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

## Etapa 3

**Precondiciones comunes:** las mismas de la Etapa 0 (terminal en `processing`, venv activado, `EE_PROJECT` cargada).
**Paso 0 (una sola vez, antes de empezar):** vaciar `output` para que cada caso genere sus propios archivos:
`Remove-Item output\*`
**Cómo leer las imágenes con máscara:** el **magenta** marca lo que la máscara considera nube o sombra; el borde amarillo es el lote.

### CP-HU07-01 — Comparación de Cloud Score+ con SCL
- **Cubre:** HU-07 CA5.
- **Pasos:** `python -m satag.comparar_mascaras ..\data\lote-arroyo-cabral-01.geojson --fechas 2026-11-09 2026-10-12 2026-09-10 2026-10-15`
- **Esperado:** primera línea con "Umbral Cloud Score+ (cs_cdf): 0.6" y, en % del lote (CS+ desp. / SCL desp. / Coinciden / Solo CS+ / Solo SCL):
  - 09/11: 100,0 / 100,0 / 100,0 / 0,0 / 0,0
  - 12/10: 0,0 / 0,0 / 100,0 / 0,0 / 0,0
  - 10/09: 51,8 / 0,0 / 48,2 / 51,8 / 0,0
  - 15/10: 0,0 / 40,6 / 59,4 / 0,0 / 40,6
- **Real:** Coincide con lo esperado (ejecutado por Claude a pedido de Gaston).
- **Estado:** Pasó · **Fecha:** 2026-12-23

### CP-HU07-02 — Validación visual de la fecha parcial (10/09)
- **Cubre:** HU-07 CA4 y CA5. **Único control** de que el magenta marca lo tapado (y no lo despejado).
- **Pasos:**
  1. `python -m satag.ver_imagen ..\data\lote-arroyo-cabral-01.geojson --fecha 2026-09-10`
  2. El mismo comando con `--mascara cloud-score`.
  3. El mismo comando con `--mascara scl`.
  4. Abrir las tres imágenes `output\arroyo-cabral-01_2026-09-10_rgb*.png` y compararlas.
- **Esperado:**
  - Sin máscara: el lote verde, con nubes blancas sueltas (una grande al norte y otras más tenues al oeste y al suroeste).
  - Con `cloud-score`: el magenta cubre **esas nubes** y deja sin pintar el centro y el sureste del lote.
  - Con `scl`: el magenta cubre **todo el lote** y también lotes vecinos que en la foto se ven despejados.
- **Real:** Coincide en lo principal (ejecutado por Claude a pedido de Gaston): el magenta de `cloud-score` cubre las nubes y SCL pinta todo el lote (menos un píxel) y vecinos despejados. Precisión sobre lo esperado: además de las nubes blancas, `cloud-score` pinta la neblina tenue del suroeste, que llega hasta el centro, y manchas en el borde este; quedan sin pintar el centro-norte y la mayor parte del sureste.
- **Estado:** Pasó · **Fecha:** 2026-12-23

### CP-HU07-03 — Validación visual de una fecha que SCL deja pasar (15/10)
- **Cubre:** HU-07 CA4 y CA5.
- **Pasos:** generar las tres imágenes del 15/10 (sin máscara, `--mascara cloud-score` y `--mascara scl`) y compararlas.
- **Esperado:**
  - Sin máscara: el lote cubierto de nubes, neblina y sombras en toda su superficie.
  - Con `cloud-score`: todo el lote en magenta.
  - Con `scl`: queda una zona del lote **sin pintar**, que en la foto sin máscara es nube rota o sombra (por eso SCL se descarta en D20).
- **Real:** Coincide con lo esperado (ejecutado por Claude a pedido de Gaston).
- **Estado:** Pasó · **Fecha:** 2026-12-23

### CP-HU07-04 — Fechas despejada y nublada con Cloud Score+
- **Cubre:** HU-07 CA4.
- **Pasos:** generar `--mascara cloud-score` para el 09/11 y para el 12/10, y abrir las dos imágenes.
- **Esperado:** 09/11 sin magenta sobre el lote; 12/10 toda la imagen en magenta.
- **Real:** Coincide con lo esperado (ejecutado por Claude a pedido de Gaston).
- **Estado:** Pasó · **Fecha:** 2026-12-23

### CP-HU08-01 — Porcentaje del lote despejado en la búsqueda
- **Cubre:** HU-08 CA1 y CA3. **Único control** de que el comando pide y muestra la columna.
- **Pasos:** `python -m satag.buscar_imagenes ..\data\lote-arroyo-cabral-01.geojson --desde 2026-09-01 --hasta 2026-11-30`
- **Esperado:**
  - "23 imágenes", con las columnas "Nubes tile %" y "Lote desp. %".
  - 22/09: 92,3 en la escena y **100,0** en el lote; 29/11: 10,5 en la escena y **0,0** en el lote; 10/09: **51,8** en el lote.
  - Al final, dos notas: la de la nubosidad de la escena y la que explica "Lote desp. %" (Cloud Score+, cs_cdf ≥ 0,6).
- **Real:** Coincide con lo esperado (ejecutado por Claude a pedido de Gaston). El 05/10 figura con 88,7 acá y con 88,8 en `analizar_ndvi`: la búsqueda pondera los píxeles del borde y el análisis cuenta píxeles enteros.
- **Estado:** Pasó · **Fecha:** 2026-12-23

### CP-HU09-01 — Imágenes con poca superficie válida
- **Cubre:** HU-09 CA1 y CA3.
- **Pasos:**
  1. `python -m satag.analizar_ndvi ..\data\lote-arroyo-cabral-01.geojson --fecha 2026-10-12`
  2. El mismo comando con `--fecha 2026-09-10`.
  3. `Get-ChildItem output\*_ndvi*`
- **Esperado:**
  - 12/10: "La imagen del 2026-10-12 tiene 0.0 % del lote sin nubes ni sombras (mínimo: 80 %). No se analiza."
  - 10/09: lo mismo con "51.8 %".
  - El paso 3 no lista ningún archivo.
- **Real:** Coincide con lo esperado (ejecutado por Claude a pedido de Gaston).
- **Estado:** Pasó · **Fecha:** 2026-12-23

### CP-HU09-02 — Imagen por encima del mínimo, con parte del lote tapada
- **Cubre:** HU-07 CA2 y HU-09 CA1.
- **Pasos:**
  1. `python -m satag.analizar_ndvi ..\data\lote-arroyo-cabral-01.geojson --fecha 2026-10-05`
  2. Abrir `output\arroyo-cabral-01_2026-10-05_ndvi.png`.
- **Esperado:**
  - "Píxeles del lote: 8361 | válidos: 7421 (88.8 %)" y NDVI medio ≈ 0,194.
  - En el mapa, un sector del lote **en gris**, con la referencia "Sin dato (nubes o sombras)" en la leyenda: es la parte que estaba tapada por nubes o sombras, que no entra en las estadísticas.
- **Real:** Coincide con lo esperado (ejecutado por Claude a pedido de Gaston): 7421 válidos, media 0,194 y dos sectores tapados, en gris y con su referencia en la leyenda (repetido el 2026-12-25; el 2026-12-23 se veían transparentes). Observación: quedan sombras tenues sin enmascarar alrededor de esos sectores y una franja de NDVI más alto al noreste (0,46 ha) que no aparece el 25/09 ni el 01/11; parece un artefacto de la imagen. A tener en cuenta en la Etapa 4.
- **Estado:** Pasó · **Fecha:** 2026-12-25

## Etapa 4

**Precondiciones comunes:** las mismas de la Etapa 0 (terminal en `processing`, venv activado, `EE_PROJECT` cargada).
**Paso 0 (una sola vez, antes de empezar):** vaciar `output` para que cada caso genere sus propios archivos:
`Remove-Item output\*`

### CP-HU10-01 — Zonas anómalas en la consola
- **Cubre:** HU-10 CA2 y CA3, HU-11 CA1.
- **Pasos:** `python -m satag.analizar_ndvi ..\data\lote-arroyo-cabral-vecino-norte.geojson --fecha 2026-09-02`
- **Esperado:**
  - "Zonas anómalas: 2 (más de 0.10 de diferencia con la mediana del lote (0.704), desde 0.20 ha)".
  - Zona 1: NDVI bajo, 8,32 ha, NDVI medio 0,562. Zona 2: NDVI alto, 1,28 ha, NDVI medio 0,823.
  - Al final, el aviso de que el NDVI no diagnostica la causa.
- **Real:** Coincide con lo esperado (ejecutado por Claude a pedido de Gaston).
- **Estado:** Pasó · **Fecha:** 2026-12-23

### CP-HU10-02 — Contorno de las zonas en el mapa
- **Cubre:** HU-10 CA2. **Único control** de que el comando dibuja las zonas en el mapa.
- **Precondición:** haber ejecutado CP-HU10-01.
- **Pasos:** abrir `output\arroyo-cabral-vecino-norte_2026-09-02_ndvi.png`.
- **Esperado:**
  - Zona 1: contorno **naranja continuo** al este, sobre la parte más clara del lote.
  - Zona 2: contorno **azul punteado** al norte, sobre la parte más oscura.
  - Cada zona tiene su número al lado, y abajo hay una leyenda con "NDVI bajo" y "NDVI alto".
- **Real:** Coincide con lo esperado (ejecutado por Claude a pedido de Gaston).
- **Estado:** Pasó · **Fecha:** 2026-12-23

### CP-HU11-01 — Ubicación de los polígonos
- **Cubre:** HU-11 CA1.
- **Precondición:** haber ejecutado CP-HU10-01.
- **Pasos:**
  1. Entrar a https://geojson.io y arrastrar al mapa `output\arroyo-cabral-vecino-norte_2026-09-02_ndvi_zonas.geojson`.
  2. Hacer clic en cada polígono para ver sus propiedades.
- **Esperado:**
  - Dos polígonos dentro del pivote que está al norte del lote propio, junto a la ruta: uno grande al este y uno chico al norte, como en el mapa de CP-HU10-02.
  - Propiedades: `numero` 1, `tipo` baja, `superficie_ha` 8.32, `ndvi_medio` 0.562; y `numero` 2, `tipo` alta, `superficie_ha` 1.28, `ndvi_medio` 0.823.
  - El fondo del mapa puede ser de otra fecha: se controla la ubicación, no los colores.
- **Real:** Coincide con lo esperado (ejecutado por Claude a pedido de Gaston): sobre el fondo satelital, los dos polígonos caen dentro del círculo de riego, al este de la RPS 358.
- **Estado:** Pasó · **Fecha:** 2026-12-23

### CP-HU12-01 — Descarte de las zonas chicas
- **Cubre:** HU-12 CA1.
- **Pasos:** `python -m satag.analizar_ndvi ..\data\lote-arroyo-cabral-01.geojson --fecha 2026-09-15`
- **Esperado:** "Zonas anómalas: 1", NDVI alto, 0,26 ha, NDVI medio 0,552. Sin el mínimo aparecería también una zona baja de 0,11 ha junto al casco, que no debe figurar.
- **Real:** Coincide con lo esperado (ejecutado por Claude a pedido de Gaston).
- **Estado:** Pasó · **Fecha:** 2026-12-23

## Etapa 5

**Precondiciones comunes:** las mismas de la Etapa 0.

### CP-HU13-01 — Tabla y CSV de la serie
- **Cubre:** HU-13 CA1.
- **Pasos:** `python -m satag.ver_serie ..\data\lote-arroyo-cabral-01.geojson --desde 2026-09-01 --hasta 2026-11-30`
- **Esperado:**
  - "23 imágenes | útiles: 9".
  - La tabla muestra solo las 9 útiles: de 0,841 el 02/09 a 0,183 el 09/11. No figura el 10/09 (51,8 % despejado).
  - El CSV tiene las 23 imágenes, con `utilizada` en `si` para 9 y en `no` para 14.
- **Real:** Coincide con lo esperado (ejecutado por Claude a pedido de Gaston).
- **Estado:** Pasó · **Fecha:** 2026-12-23

### CP-HU13-02 — Gráfico de la serie
- **Cubre:** HU-13 CA1. Es el único control de las marcas de imágenes descartadas.
- **Precondición:** haber ejecutado CP-HU13-01.
- **Pasos:** abrir `output\arroyo-cabral-01_2026-09-01_2026-11-30_serie.png`.
- **Esperado:**
  - Escala vertical de 0 a 1 y 9 puntos unidos por una línea: baja en septiembre y queda cerca de 0,2 desde octubre.
  - 14 marcas grises sobre el eje de fechas, una por cada imagen descartada, con su leyenda.
- **Real:** Coincide con lo esperado (ejecutado por Claude a pedido de Gaston): 9 puntos y 14 marcas, que suman las 23 imágenes.
- **Estado:** Pasó · **Fecha:** 2026-12-23

### CP-HU14-01 — Mapa de diferencias
- **Cubre:** HU-14 CA1.
- **Pasos:** `python -m satag.comparar_fechas ..\data\lote-arroyo-cabral-01.geojson --inicial 2026-09-02 --final 2026-10-05` y abrir el PNG generado.
- **Esperado:**
  - Consola: 7421 de 8361 píxeles con dato en las dos fechas (88,8 %); NDVI medio 0,842 → 0,194; cambio medio -0,648.
  - Mapa: lote casi todo marrón (bajó); en gris, las nubes y sombras del 05/10; casi sin cambio junto al casco, al noroeste. Escala de -0,8 a 0,8.
- **Real:** Coincide con lo esperado (ejecutado por Claude a pedido de Gaston). La franja más clara del este es el probable artefacto de sombra del 05/10, ya anotado como limitación.
- **Estado:** Pasó · **Fecha:** 2026-12-23

### CP-HU14-02 — Fechas que no se pueden comparar
- **Cubre:** HU-14 CA1 (fechas válidas).
- **Pasos:**
  1. `python -m satag.comparar_fechas ..\data\lote-arroyo-cabral-01.geojson --inicial 2026-09-02 --final 2026-09-10`
  2. `python -m satag.comparar_fechas ..\data\lote-arroyo-cabral-01.geojson --inicial 2026-10-05 --final 2026-09-02`
- **Esperado:** (1) avisa que el 10/09 tiene 51,8 % despejado y que el mínimo es 80 %; (2) avisa que la fecha inicial tiene que ser anterior a la final. Ninguno genera archivos.
- **Real:** Coincide con lo esperado (ejecutado por Claude a pedido de Gaston); los dos terminan con código de salida 1.
- **Estado:** Pasó · **Fecha:** 2026-12-23

## Etapa 6

**Precondiciones comunes:** Docker en ejecución y la API levantada desde `backend` con `.\mvnw spring-boot:test-run` (base vacía). Los pedidos se hacen con un cliente HTTP que conserve las cookies, enviando el valor de la cookie `XSRF-TOKEN` en el encabezado `X-XSRF-TOKEN`. El token cambia al entrar y al salir.

### CP-HU15-01 — Registro, entrada y salida
- **Cubre:** HU-15 CA1.
- **Pasos:**
  1. `GET /api/sesion` sin haber entrado.
  2. `POST /api/usuarios` con email `Ana@satag.test`, contraseña y nombre.
  3. `POST /api/sesion` (formulario `email` y `password`) con una contraseña incorrecta y después con la correcta.
  4. `GET /api/sesion`, `DELETE /api/sesion`, y otra vez `GET` con la cookie anterior.
- **Esperado:** (1) 401. (2) 201, con el email en minúsculas y sin la contraseña. (3) 401 "Email o contraseña incorrectos" y después 204, con la cookie de sesión `HttpOnly` y `SameSite=Lax`. (4) 200 con los datos del usuario, 204, y 401: la cookie vieja ya no sirve.
- **Real:** Coincide con lo esperado (ejecutado por Claude a pedido de Gaston).
- **Estado:** Pasó · **Fecha:** 2026-12-23

### CP-HU16-01 — Establecimientos de dos usuarios
- **Cubre:** HU-16 CA1 y CA2.
- **Pasos:** con dos usuarios, Ana crea "La Juanita"; Beto lista los suyos e intenta ver y borrar el de Ana; Ana lista los suyos. Con un lote cargado (CP-HU17-01), Ana intenta borrar el establecimiento; después borra el lote y el establecimiento.
- **Esperado:** 201 al crear; la lista de Beto está vacía y recibe 404 al ver y al borrar; Ana sigue viendo el suyo. Con un lote, el borrado responde 409 "El establecimiento tiene lotes: primero hay que borrarlos"; sin lotes, 204.
- **Real:** Coincide con lo esperado (ejecutado por Claude a pedido de Gaston).
- **Estado:** Pasó · **Fecha:** 2026-12-23

### CP-HU17-01 — Alta del lote real
- **Cubre:** HU-17 CA1 y CA2.
- **Pasos:** `POST /api/establecimientos/{id}/lotes` con la geometría de `data/lote-arroyo-cabral-01.geojson`; después, con un polígono cuyos lados se cruzan; Beto pide el lote de Ana.
- **Esperado:** 201 con el polígono y una superficie de 87,64 ha (± 0,1); 400 con el error en `geometria`; 404 para Beto.
- **Real:** Coincide con lo esperado (ejecutado por Claude a pedido de Gaston): superficie de 87,58 ha. La diferencia con Earth Engine está explicada en las limitaciones del doc 00.
- **Estado:** Pasó · **Fecha:** 2026-12-23

## Etapa 7

**Precondiciones comunes:** Docker en ejecución, `.env` completo con la clave de la cuenta de servicio y el sistema levantado con `docker compose up --build` (base vacía). La API se usa como en la Etapa 6. Los casos se corrieron en un proyecto de Compose aparte (`-p satagprueba`), para no mezclar datos.

### CP-HU18-01 — Pedir un análisis y ver su avance
- **Cubre:** HU-18 CA1.
- **Pasos:** `POST /api/lotes/{id}/solicitudes` del lote real, del 2026-09-01 al 2026-09-30; repetir `GET /api/solicitudes/{id}` hasta que termine; `GET /api/lotes/{id}/analisis`.
- **Esperado:** 201 en estado `pendiente`; después `hecha` con 8 imágenes, e `imagenesTerminadas` sube hasta 8. Las 8 fechas son las de CP-HU02-01.
- **Real:** Coincide con lo esperado (ejecutado por Claude a pedido de Gaston): 4 fechas en `hecho` (02, 15, 22 y 25/09) y 4 en `sin_datos` (05, 10, 20 y 30/09).
- **Estado:** Pasó · **Fecha:** 2026-12-25

### CP-HU18-02 — Pedidos que no corresponden
- **Cubre:** HU-18 CA1.
- **Pasos:** pedir con la fecha inicial posterior a la final, con una fecha final futura y con un rango de más de 366 días; con otro usuario, pedir sobre el lote de Ana y ver su solicitud.
- **Esperado:** 400 en los tres primeros, con el motivo en `errores`; 404 para el otro usuario; ninguna solicitud guardada.
- **Real:** Coincide con lo esperado (ejecutado por Claude a pedido de Gaston).
- **Estado:** Pasó · **Fecha:** 2026-12-25

### CP-HU19-01 — Dos workers a la vez
- **Cubre:** HU-19 CA1.
- **Pasos:** levantar con `--scale worker=2`; pedir septiembre de 2026 en los dos lotes; revisar `docker compose logs worker`.
- **Esperado:** los dos workers procesan imágenes y ninguna aparece dos veces; todos los análisis terminan en el primer intento.
- **Real:** Coincide con lo esperado (ejecutado por Claude a pedido de Gaston): 16 análisis en 87 segundos, 7 de un worker y 9 del otro.
- **Estado:** Pasó · **Fecha:** 2026-12-25

### CP-HU19-02 — Worker cortado a la mitad
- **Cubre:** HU-19 CA1.
- **Pasos:**
  1. Pedir una fecha y cortar los workers con `docker kill` mientras el análisis está `en_proceso`.
  2. Volver a arrancar un worker y ver el estado.
  3. En la base, adelantar 31 minutos `iniciado_en`, para no esperar el tiempo real.
- **Esperado:** (2) sigue `en_proceso`: todavía no pasaron 30 minutos. (3) el worker lo rescata y termina en `hecho`, en el segundo intento y con un solo resultado.
- **Real:** Coincide con lo esperado (ejecutado por Claude a pedido de Gaston).
- **Estado:** Pasó · **Fecha:** 2026-12-25

### CP-HU19-03 — Mismo resultado que el comando
- **Cubre:** HU-19 CA2 y CA3.
- **Pasos:** ver en la API el resultado, las zonas y el mapa del lote real del 02/09/2026, y compararlos con `python -m satag.analizar_ndvi ..\data\lote-arroyo-cabral-01.geojson --fecha 2026-09-02`.
- **Esperado:** misma imagen, estadísticas, zonas y mapa.
- **Real:** Coincide con lo esperado (ejecutado por Claude a pedido de Gaston): NDVI medio 0,841, dos zonas bajas de 0,90 y 0,48 ha, y los mapas son iguales píxel a píxel.
- **Estado:** Pasó · **Fecha:** 2026-12-25

### CP-HU20-01 — Levantar todo y conservar los datos
- **Cubre:** HU-20 CA1.
- **Pasos:** `docker compose up`; después, `docker compose down` y otra vez `up`.
- **Esperado:** la base y la API quedan `healthy` y el worker informa "Worker listo". Al volver a levantar, siguen el usuario y sus análisis.
- **Real:** Coincide con lo esperado (ejecutado por Claude a pedido de Gaston).
- **Estado:** Pasó · **Fecha:** 2026-12-25

### CP-HU20-02 — La clave no se filtra
- **Cubre:** HU-20 CA2.
- **Pasos:** buscar el identificador de la clave en todo el historial de git y en los archivos de las dos imágenes; comprobar que git ignora `.env`; ver con qué cuenta se conecta el worker.
- **Esperado:** ninguna aparición; `.env` ignorado; el worker usa la cuenta de servicio `satag-worker`.
- **Real:** Coincide con lo esperado (ejecutado por Claude a pedido de Gaston).
- **Estado:** Pasó · **Fecha:** 2026-12-25

## Etapa 8 — Frontend

**Precondiciones comunes:** el sistema completo levantado con `docker compose up --build`, la página en http://localhost:8090 y un usuario con un establecimiento y los dos lotes reales de `data/`. Los casos se corrieron en el navegador, en un proyecto de Compose aparte (`-p satagprueba`), para no mezclar datos.

### CP-HU21-01 — Lotes en su lugar
- **Cubre:** HU-21 CA1 y CA2.
- **Pasos:** entrar, mirar el mapa con los dos fondos (Satélite y Mapa) y elegir cada lote.
- **Esperado:** los dos lotes figuran con su nombre y superficie (87,58 y 64,27 ha); los contornos coinciden con los bordes de la imagen satelital y quedan al este de la ruta; al elegir uno, el mapa se centra en él y lo resalta.
- **Real:** Coincide con lo esperado (ejecutado por Claude a pedido de Gaston). Los contornos coinciden con los bordes de la imagen y quedan al este de la ruta (RPS 358).
- **Estado:** Pasó · **Fecha:** 2026-12-25

### CP-HU22-01 — Dibujar, corregir y borrar un lote
- **Cubre:** HU-22 CA1.
- **Pasos:** "Dibujar un lote", marcar cuatro esquinas y cerrar en la primera; guardar; "Editar", arrastrar un punto y guardar; "Borrar" y confirmar.
- **Esperado:** el lote aparece en la lista con su superficie, que cambia después de editarlo; al borrarlo desaparece de la lista y del mapa.
- **Real:** Coincide con lo esperado (ejecutado por Claude a pedido de Gaston): 2,90 ha al dibujarlo y 4,51 ha después de arrastrar una esquina.
- **Estado:** Pasó · **Fecha:** 2026-12-25

### CP-HU22-02 — Polígono cruzado
- **Cubre:** HU-22 CA2.
- **Pasos:** dibujar un lote con forma de moño y guardarlo; quitar un vértice con clic derecho y volver a guardar.
- **Esperado:** el primer intento se rechaza con "El polígono no es válido: sus lados se cruzan o se tocan" y lo dibujado se conserva; el segundo se guarda.
- **Real:** Coincide con lo esperado (ejecutado por Claude a pedido de Gaston).
- **Estado:** Pasó · **Fecha:** 2026-12-25

### CP-HU22-03 — Qué pasa con los análisis al editar
- **Cubre:** HU-22 CA3.
- **Pasos:** en un lote con análisis, cambiar solo el nombre y guardar; tocar "Borrar" y cancelar; mover un punto del borde y guardar.
- **Esperado:** con el nombre no hay aviso y los análisis siguen; "Borrar" avisa que también se pierden los análisis; al mover el borde avisa antes de guardar, y después el lote queda sin análisis.
- **Real:** Coincide con lo esperado (ejecutado por Claude a pedido de Gaston): los 6 análisis siguieron con el cambio de nombre y ninguno con el de borde.
- **Estado:** Pasó · **Fecha:** 2026-12-25

### CP-HU23-01 — Resultado de una fecha
- **Cubre:** HU-23 CA1.
- **Pasos:** pedir enero de 2026 para el lote real, elegir el 18/01/2026 y comparar lo que se ve con `GET /api/lotes/{id}/analisis` y `GET /api/analisis/{id}/zonas`.
- **Esperado:** el mapa muestra el NDVI dentro del contorno, con su escala de 0 a 1; las estadísticas y las zonas coinciden con los datos de la API.
- **Real:** Coincide con lo esperado (ejecutado por Claude a pedido de Gaston): NDVI medio 0,85, mediana 0,87, y cuatro zonas bajas de 1,38, 1,16, 1,01 y 0,24 ha.
- **Estado:** Pasó · **Fecha:** 2026-12-25

### CP-HU23-02 — Aviso y atribución
- **Cubre:** HU-23 CA2.
- **Pasos:** con un resultado a la vista, recorrer el panel hasta el final.
- **Esperado:** se leen el aviso de que el NDVI no diagnostica la causa y "Contiene datos modificados de Copernicus Sentinel 2026", con el ID de la imagen.
- **Real:** Coincide con lo esperado (ejecutado por Claude a pedido de Gaston).
- **Estado:** Pasó · **Fecha:** 2026-12-25

### CP-HU24-01 — Serie temporal
- **Cubre:** HU-24 CA1 y CA2.
- **Pasos:** con enero de 2026 analizado, comparar los puntos del gráfico con la API; pasar el mouse por un punto y tocar otro.
- **Esperado:** hay un punto por cada análisis `hecho` y ninguno por los `sin_datos`; al pasar el mouse se leen la fecha y el valor; al tocar un punto, el mapa, las zonas y las estadísticas pasan a esa fecha.
- **Real:** Coincide con lo esperado (ejecutado por Claude a pedido de Gaston): 4 puntos (03, 13, 18 y 23/01) y 2 imágenes descartadas por nubes (08 y 28/01).
- **Estado:** Pasó · **Fecha:** 2026-12-25

## Etapa 9 — Informe y demo

**Precondiciones comunes:** la demo publicada en https://satag.onrender.com (Render, Neon y worker en GitHub Actions, todo en planes gratuitos), con la cuenta de demostración abierta y los dos lotes reales de `data/` analizados del 27/12/2025 al 26/12/2026.

### CP-HU25-01 — Informe completo
- **Cubre:** HU-25 CA1.
- **Pasos:** elegir el lote vecino, la imagen del 02/09/2026 y "Ver informe"; comparar los valores con CP-HU10-01.
- **Esperado:** figuran el mapa de NDVI y el de zonas, las estadísticas, la fecha y el ID de cada imagen, el aviso de que el NDVI no diagnostica la causa y la atribución a Copernicus. NDVI medio 0,69 y dos zonas: una baja de 8,32 ha y una alta de 1,28 ha.
- **Real:** Coincide con lo esperado (ejecutado por Claude a pedido de Gaston): los mismos valores y zonas que en CP-HU10-01, 41 fechas con su ID y 46 imágenes descartadas.
- **Estado:** Pasó · **Fecha:** 2026-12-26

### CP-HU25-02 — Informe en PDF
- **Cubre:** HU-25 CA1, en papel o PDF.
- **Pasos:** con el mismo informe, generar el PDF en A4 y mirar todas las hojas.
- **Esperado:** salen solo el informe, sin botones ni panel; los mapas y la escala conservan los colores; ningún mapa ni fila de la tabla queda cortado entre dos hojas.
- **Real:** Coincide con lo esperado (ejecutado por Claude a pedido de Gaston): tres hojas, con el encabezado de la tabla repetido en la tercera. El PDF se generó con Edge en una copia local del mismo código, con los mismos lotes y fechas, no desde la demo. En la primera ejecución, la última línea de la tabla pisaba el texto "Imágenes descartadas por nubes"; se corrigió y se generó de nuevo.
- **Estado:** Pasó · **Fecha:** 2026-12-26

### CP-HU26-01 — Recorrido en la demo
- **Cubre:** HU-26 CA1.
- **Pasos:** elegir un lote, pedir un análisis de fechas nuevas desde el formulario y esperar la corrida programada del worker, sin arrancarla a mano.
- **Esperado:** el pedido pasa a "Listo" y las imágenes nuevas se pueden ver en el mapa; todo funciona por HTTPS y sin servicios pagos.
- **Real:** Coincide con lo esperado (ejecutado por Claude a pedido de Gaston). Se pidió "Vecino norte (con riego)" del 19 al 26/12/2025 el 2026-12-26 a las 13:32. GitHub lanzó la siguiente corrida programada a las 17:21, 3 h 49 min después. Al revisarlo el 2026-12-28, el pedido estaba en "Listo: 3 imágenes revisadas", y las tres (19, 24 y 26/12/2025) se vieron en el mapa con sus zonas: NDVI medio 0,41, 0,56 y 0,62. Todos los pedidos de la página fueron por HTTPS, con los planes gratuitos de Render, Neon y GitHub Actions.
- **Estado:** Pasó · **Fecha:** 2026-12-28

### CP-HU26-02 — Demo dormida
- **Cubre:** HU-26 CA1, con el servidor apagado por falta de uso.
- **Pasos:** dejar la demo más de 15 minutos sin pedidos y abrir la página.
- **Esperado:** la página carga enseguida, avisa que el servidor está arrancando y sigue sola hasta el inicio de sesión, sin recargarla. Después de entrar están los mismos lotes y análisis.
- **Real:** La página cargó enseguida, avisó a los 5 segundos y siguió sola a los 39, sin recargarla (ejecutado por Claude a pedido de Gaston). La primera redacción esperaba ver los lotes sin volver a entrar, y se marcó "Falló": las sesiones viven en la memoria de la API y se pierden cuando el servidor se duerme. Gaston lo aceptó como límite de la demo gratuita el 2026-12-26 y se corrigió lo esperado. Después de entrar estaban los dos lotes y sus 174 análisis.
- **Estado:** Pasó · **Fecha:** 2026-12-26

### CP-HU26-03 — Límite de intentos en la demo
- **Cubre:** la protección del inicio de sesión de la demo, detrás de los servidores de Render.
- **Pasos:** siete intentos fallidos seguidos con el mismo email inventado: por la página, directo a la API y con una IP falsa distinta en cada pedido.
- **Esperado:** cinco respuestas 401 y después 429 en los tres casos; otro email desde la misma IP sigue recibiendo 401.
- **Real:** Coincide con lo esperado (ejecutado por Claude a pedido de Gaston): 401 cinco veces y 429 desde el sexto intento, en los tres casos. Antes de `70a262d` fallaba: la API tomaba como visitante a un servidor intermedio, distinto en cada pedido.
- **Estado:** Pasó · **Fecha:** 2026-12-26
