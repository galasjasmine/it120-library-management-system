#!/bin/sh
# Runs every time the web container starts, before the web server.
set -e

echo "==> Preparing database at ${POSTGRES_HOST:-?}:${POSTGRES_PORT:-5432}/${POSTGRES_DB:-?}"
flask init-db

if [ "${SEED_DATA:-false}" = "true" ]; then
  echo "==> Loading sample data (only if the database is empty)"
  flask seed-db
fi

echo "==> Starting: $*"
exec "$@"
