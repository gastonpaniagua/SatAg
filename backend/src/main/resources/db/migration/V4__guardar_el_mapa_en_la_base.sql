-- El mapa pasa de un archivo en una carpeta compartida a la base: así la API y el worker pueden estar en equipos
-- distintos, y borrar un lote borra también sus mapas. Pesa unos 10 KB.

-- La base no puede leer los archivos viejos: lo ya analizado vuelve a la cola y el worker lo recalcula.
UPDATE analisis SET estado = 'pendiente', intentos = 0, iniciado_en = NULL, terminado_en = NULL
WHERE id IN (SELECT analisis_id FROM resultado_ndvi);
DELETE FROM zona_anomala;
DELETE FROM resultado_ndvi;

ALTER TABLE resultado_ndvi DROP COLUMN png_ruta;
ALTER TABLE resultado_ndvi ADD COLUMN png bytea NOT NULL;
