# PostgreSQL 17 con PostGIS para el servidor de la demo, que es ARM: la imagen oficial de PostGIS es solo x86.
# Los paquetes son del repositorio oficial de PostgreSQL, que esta imagen ya trae configurado.
FROM postgres:17-trixie
RUN apt-get update \
    && apt-get install -y --no-install-recommends postgresql-17-postgis-3 \
    && rm -rf /var/lib/apt/lists/*
