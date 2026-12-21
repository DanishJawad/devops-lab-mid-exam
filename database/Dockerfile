# Postgres with the Lab Notes schema baked in (replaces the mid-term's create-on-first-connect).
FROM postgres:16-alpine
COPY init.sql /docker-entrypoint-initdb.d/init.sql
