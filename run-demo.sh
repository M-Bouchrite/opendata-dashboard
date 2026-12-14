#!/bin/sh
# Start this project only. This does not stop or remove any other containers.
set -eu
cd "$(dirname "$0")"
if ! docker info >/dev/null 2>&1; then
    echo "Start Docker Desktop, wait until it is running, then retry." >&2
    exit 1
fi
docker compose config --quiet
docker compose up --build --wait
docker compose ps
echo "Dashboard: http://127.0.0.1:8080/"
if [ "$(uname -s)" = Darwin ]; then
    open http://127.0.0.1:8080/ || true
fi
echo "Checking both containers and requesting a live parking count..."
docker compose exec -T dashboard python -B - < tests/check_live.py
