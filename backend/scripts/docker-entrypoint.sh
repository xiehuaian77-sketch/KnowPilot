#!/bin/sh
# Apply migrations and seed the admin from ADMIN_EMAIL / ADMIN_PASSWORD, then
# exec the container command (uvicorn).
set -eu

if [ "${RUN_MIGRATIONS:-true}" = "true" ]; then
  echo "Applying database migrations..."
  i=0
  until knowpilot db upgrade; do
    i=$((i + 1))
    if [ "$i" -ge 20 ]; then
      echo "Migrations failed after ${i} attempts"
      exit 1
    fi
    echo "Database not ready (attempt ${i}), retrying..."
    sleep 2
  done
fi

if [ "${SEED_ADMIN:-true}" = "true" ]; then
  python -m app.core.bootstrap
fi

exec "$@"
