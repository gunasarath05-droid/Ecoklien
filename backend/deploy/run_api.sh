#!/bin/bash
# Starts the API (gunicorn) when it is not already running.
# Cron runs it every minute, so it also comes back after a reboot or a crash:
#   * * * * *  bash /home/ecoklien-api/htdocs/api.ecoklien.com/backend/deploy/run_api.sh 8090
# The argument is the site's App Port from CloudPanel (Settings tab).
# After a code update, reload with:  kill -HUP "$(cat gunicorn.pid)"

cd "$(dirname "$0")/.." || exit 1
PORT="${1:-8090}"
PIDFILE="gunicorn.pid"

if [ -f "$PIDFILE" ] && kill -0 "$(cat "$PIDFILE")" 2>/dev/null; then
  exit 0
fi

exec .venv/bin/gunicorn config.wsgi:application \
  --bind "127.0.0.1:${PORT}" \
  --workers 2 \
  --pid "$PIDFILE" \
  --daemon \
  --access-logfile gunicorn-access.log \
  --error-logfile gunicorn-error.log
