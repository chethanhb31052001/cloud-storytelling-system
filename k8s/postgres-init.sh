#!/bin/bash
set -e

echo "Initializing Cloud Storytelling database schema..."

psql \
  --username "$POSTGRES_USER" \
  --dbname "$POSTGRES_DB" \
  --file=/opt/db-init/schema.sql

echo "Creating application database role..."

psql \
  --username "$POSTGRES_USER" \
  --dbname "$POSTGRES_DB" \
  --set=app_password="$APP_DB_PASSWORD" \
  --file=/opt/db-init/roles.sql

echo "Database initialization completed successfully."
