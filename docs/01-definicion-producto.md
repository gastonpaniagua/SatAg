# 01 — Definición del producto

## Problema
Recorrer un lote completo para detectar sectores con problemas lleva tiempo, y muchas veces el problema se descubre tarde. Las imágenes satelitales gratuitas permiten ver todo el lote cada pocos días, pero hace falta procesarlas: descartar nubes, calcular índices y señalar qué sectores se comportan distinto.

## Usuarios
| Usuario | Qué necesita |
|---|---|
| Productor | Ver el estado de sus lotes y saber dónde mirar primero. |
| Asesor agronómico | Comparar lotes y fechas, y llevar un informe a la recorrida. |

## Qué hace SatAg (v1)
1. Registrar establecimientos y lotes con su polígono.
2. Buscar las imágenes Sentinel-2 disponibles de un lote.
3. Calcular el NDVI de una fecha, descartando nubes y sombras.
4. Señalar las zonas del lote con NDVI significativamente distinto al resto.
5. Mostrar la evolución del NDVI a lo largo de la campaña.
6. Mostrar lotes, mapas NDVI y zonas en un mapa interactivo.
7. Generar un informe del lote con estadísticas y mapas.

## Qué NO hace
- **No diagnostica.** El NDVI muestra diferencias en la vegetación, pero no dice si se deben a una enfermedad, una plaga, una falta de nutrientes, agua o a otra causa. SatAg indica **dónde** mirar; la causa la determina una recorrida a campo.
- No genera recomendaciones de manejo ni prescripciones.

## Criterios de éxito de la v1
- Funciona con datos reales de lotes de Córdoba.
- Cada número que se muestra se puede rastrear hasta una imagen concreta (fecha e ID).
- Las imágenes con nubes sobre el lote no producen resultados engañosos.
- Los resultados se validan contra lo que se ve en la imagen en color real.
