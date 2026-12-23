CREATE TABLE usuario (
    id            bigint      GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    email         text        NOT NULL,
    password_hash text        NOT NULL,
    nombre        text        NOT NULL,
    creado_en     timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT usuario_email_unico UNIQUE (email),
    -- Sin esto, Ana@x.com y ana@x.com serían dos cuentas distintas.
    CONSTRAINT usuario_email_en_minusculas CHECK (email = lower(email))
);

CREATE TABLE establecimiento (
    id         bigint      GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    usuario_id bigint      NOT NULL,
    nombre     text        NOT NULL,
    localidad  text,
    creado_en  timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT establecimiento_usuario_fk FOREIGN KEY (usuario_id) REFERENCES usuario (id),
    -- El índice de esta restricción también sirve para listar los establecimientos de un usuario.
    CONSTRAINT establecimiento_nombre_unico UNIQUE (usuario_id, nombre)
);

CREATE TABLE lote (
    id                 bigint                  GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    establecimiento_id bigint                  NOT NULL,
    nombre             text                    NOT NULL,
    geom               geometry(Polygon, 4326) NOT NULL,
    -- La calcula la base sobre el elipsoide (geography): nunca queda desactualizada respecto del polígono.
    superficie_ha      numeric(12, 4)          GENERATED ALWAYS AS (ST_Area(geom::geography) / 10000) STORED,
    creado_en          timestamptz             NOT NULL DEFAULT now(),
    CONSTRAINT lote_establecimiento_fk FOREIGN KEY (establecimiento_id) REFERENCES establecimiento (id),
    CONSTRAINT lote_nombre_unico UNIQUE (establecimiento_id, nombre),
    -- Un polígono vacío es "válido" para ST_IsValid: hay que rechazarlo aparte.
    CONSTRAINT lote_geom_valida CHECK (ST_IsValid(geom) AND NOT ST_IsEmpty(geom))
);

CREATE INDEX lote_geom_idx ON lote USING gist (geom);
