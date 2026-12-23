-- Contrato entre la API y el worker de Python (docs/03 y docs/04). Borrar un lote borra sus análisis:
-- son datos calculados, que se pueden volver a pedir.

CREATE TABLE solicitud_analisis (
    id            bigint      GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    lote_id       bigint      NOT NULL,
    desde         date        NOT NULL,
    hasta         date        NOT NULL,
    estado        text        NOT NULL DEFAULT 'pendiente',
    intentos      int         NOT NULL DEFAULT 0,
    error_mensaje text,
    creado_en     timestamptz NOT NULL DEFAULT now(),
    iniciado_en   timestamptz,
    terminado_en  timestamptz,
    CONSTRAINT solicitud_lote_fk FOREIGN KEY (lote_id) REFERENCES lote (id) ON DELETE CASCADE,
    CONSTRAINT solicitud_rango_valido CHECK (desde <= hasta),
    CONSTRAINT solicitud_estado_valido CHECK (estado IN ('pendiente', 'en_proceso', 'hecha', 'sin_imagenes', 'error')),
    CONSTRAINT solicitud_mensaje_solo_en_error CHECK ((estado = 'error') = (error_mensaje IS NOT NULL)),
    -- Redundante con la clave primaria: permite que analisis referencie la solicitud junto con su lote.
    CONSTRAINT solicitud_id_y_lote_unicos UNIQUE (id, lote_id)
);

CREATE INDEX solicitud_lote_idx ON solicitud_analisis (lote_id);
-- El worker toma siempre la pendiente más antigua.
CREATE INDEX solicitud_pendiente_idx ON solicitud_analisis (creado_en) WHERE estado = 'pendiente';

CREATE TABLE analisis (
    id            bigint      GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    solicitud_id  bigint      NOT NULL,
    lote_id       bigint      NOT NULL,
    fecha_imagen  date        NOT NULL,
    estado        text        NOT NULL DEFAULT 'pendiente',
    intentos      int         NOT NULL DEFAULT 0,
    error_mensaje text,
    creado_en     timestamptz NOT NULL DEFAULT now(),
    iniciado_en   timestamptz,
    terminado_en  timestamptz,
    -- Con las dos columnas, un análisis no puede ser de un lote distinto al de su solicitud.
    CONSTRAINT analisis_solicitud_fk FOREIGN KEY (solicitud_id, lote_id)
        REFERENCES solicitud_analisis (id, lote_id) ON DELETE CASCADE,
    CONSTRAINT analisis_lote_y_fecha_unicos UNIQUE (lote_id, fecha_imagen),
    CONSTRAINT analisis_estado_valido CHECK (estado IN ('pendiente', 'en_proceso', 'hecho', 'sin_datos', 'error')),
    CONSTRAINT analisis_mensaje_solo_en_error CHECK ((estado = 'error') = (error_mensaje IS NOT NULL))
);

CREATE INDEX analisis_solicitud_idx ON analisis (solicitud_id);
CREATE INDEX analisis_pendiente_idx ON analisis (creado_en) WHERE estado = 'pendiente';

CREATE TABLE resultado_ndvi (
    analisis_id     bigint                  PRIMARY KEY,
    imagen_id       text                    NOT NULL,
    adquirida_en    timestamptz             NOT NULL,
    pixeles_total   int                     NOT NULL,
    pixeles_validos int                     NOT NULL,
    ndvi_media      numeric(6, 4)           NOT NULL,
    ndvi_desvio     numeric(6, 4)           NOT NULL,
    ndvi_p10        numeric(6, 4)           NOT NULL,
    ndvi_p50        numeric(6, 4)           NOT NULL,
    ndvi_p90        numeric(6, 4)           NOT NULL,
    png_ruta        text                    NOT NULL,
    png_limites     geometry(Polygon, 4326) NOT NULL,
    CONSTRAINT resultado_analisis_fk FOREIGN KEY (analisis_id) REFERENCES analisis (id) ON DELETE CASCADE,
    CONSTRAINT resultado_pixeles_validos CHECK (pixeles_validos BETWEEN 1 AND pixeles_total)
);

CREATE TABLE zona_anomala (
    id            bigint                  GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    analisis_id   bigint                  NOT NULL,
    tipo          text                    NOT NULL,
    geom          geometry(Polygon, 4326) NOT NULL,
    superficie_ha numeric(12, 4)          NOT NULL,
    ndvi_media    numeric(6, 4)           NOT NULL,
    CONSTRAINT zona_analisis_fk FOREIGN KEY (analisis_id) REFERENCES analisis (id) ON DELETE CASCADE,
    CONSTRAINT zona_tipo_valido CHECK (tipo IN ('baja', 'alta')),
    CONSTRAINT zona_geom_valida CHECK (ST_IsValid(geom) AND NOT ST_IsEmpty(geom))
);

CREATE INDEX zona_analisis_idx ON zona_anomala (analisis_id);
CREATE INDEX zona_geom_idx ON zona_anomala USING gist (geom);
