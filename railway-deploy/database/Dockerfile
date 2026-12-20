FROM postgres:16-bookworm
# Bullseye's PGDG repository is archived; use the supported Bookworm packages.
RUN apt-get update && apt-get install -y --no-install-recommends postgresql-16-pgvector postgresql-16-postgis-3 && rm -rf /var/lib/apt/lists/*
COPY extensions.sql /docker-entrypoint-initdb.d/20-extensions.sql
