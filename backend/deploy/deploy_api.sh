#!/bin/bash
# Runs on the VPS (as ecoklien-api) after GitHub Actions copied the new backend code here.
# Stops at the first error, so a failed install or migration never reloads the running API.
#   Usage: bash deploy/deploy_api.sh [port]
set -euo pipefail

cd "$(dirname "$0")/.."
PORT="${1:-8090}"

.venv/bin/pip install -q -r requirements.txt
.venv/bin/python manage.py migrate --noinput
.venv/bin/python manage.py collectstatic --noinput -v 0

if [ -f gunicorn.pid ] && kill -0 "$(cat gunicorn.pid)" 2>/dev/null; then
  # Graceful: new workers start with the new code while the old ones finish their requests.
  kill -HUP "$(cat gunicorn.pid)"
  echo "API reloaded"
else
  bash deploy/run_api.sh "$PORT"
  echo "API started"
fi

sleep 3
curl -fsS -o /dev/null "http://127.0.0.1:${PORT}/admin/login/" && echo "API answers on port $PORT"
