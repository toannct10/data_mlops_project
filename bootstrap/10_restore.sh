#!/bin/sh
set -eu
# Docker invokes this ONLY when its own new PostgreSQL data volume is empty.
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" -c "CREATE ROLE foody_ai_readonly LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE;"
pg_restore --exit-on-error --no-owner --no-acl --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" /bootstrap/foody.dump
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" -v ai_password="$PORTABLE_AI_PASSWORD" -f /bootstrap/roles.sql

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" -f /bootstrap/011_public_ordering_reviews.sql

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" -f /bootstrap/012_optional_public_review_rating.sql

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" -f /bootstrap/013_ai_review_aspects.sql
