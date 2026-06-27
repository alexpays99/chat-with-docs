#!/usr/bin/env sh
# Container entrypoint: apply database migrations, then serve the API.
# `set -e` aborts startup if migrations fail rather than serving against a bad schema.
set -e

echo "Applying database migrations..."
alembic upgrade head

echo "Starting API on :8000..."
# --no-access-log: the request-tracing middleware already logs each request (richer).
exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --no-access-log
