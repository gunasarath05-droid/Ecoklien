#!/bin/bash
# Runs on the VPS (as ecoklien-landingpage) after GitHub Actions copied a new build to releases/<commit>.
# Switches "current" to it, reloads pm2 without downtime, and rolls back if the site does not answer.
#   Usage: bash activate_release.sh <commit> [port]
set -euo pipefail

RELEASE="$1"
export LANDING_PORT="${2:-3000}"
SITE="$HOME/htdocs/landingpage.ecoklien.com"
KEEP=3

export NVM_DIR="$HOME/.nvm"
[ -s "$NVM_DIR/nvm.sh" ] && . "$NVM_DIR/nvm.sh"
command -v pm2 >/dev/null || npm install -g pm2

cd "$SITE"
[ -f "releases/$RELEASE/server.js" ] || { echo "releases/$RELEASE/server.js not found"; exit 1; }
PREVIOUS="$(readlink current 2>/dev/null || true)"

switch_to() {
  ln -sfn "$1" current.new && mv -Tf current.new current
}

reload() {
  # The first time, replace the old manual `npm start` process with the cluster setup.
  if pm2 jlist | node -e '
      const apps = JSON.parse(require("fs").readFileSync(0, "utf8"));
      const app = apps.find((a) => a.name === "landing");
      process.exit(app && app.pm2_env.exec_mode === "cluster_mode" ? 0 : 1);'; then
    pm2 reload "$SITE/current/deploy/ecosystem.config.cjs" --update-env
  else
    pm2 delete landing >/dev/null 2>&1 || true
    pm2 start "$SITE/current/deploy/ecosystem.config.cjs"
  fi
}

healthy() {
  for _ in $(seq 1 15); do
    curl -fsS -o /dev/null "http://127.0.0.1:${LANDING_PORT}/" && return 0
    sleep 2
  done
  return 1
}

switch_to "releases/$RELEASE"
reload

if ! healthy; then
  echo "New release does not answer on port $LANDING_PORT."
  if [ -n "$PREVIOUS" ] && [ -f "$PREVIOUS/server.js" ]; then
    echo "Rolling back to $PREVIOUS"
    switch_to "$PREVIOUS"
    reload
  else
    # First deploy: bring back the processes saved before (the old manual setup).
    echo "No previous release; restoring the saved pm2 processes"
    pm2 delete landing >/dev/null 2>&1 || true
    pm2 resurrect
  fi
  exit 1
fi

pm2 save >/dev/null
echo "Live: releases/$RELEASE"

# Keep the newest releases for a quick rollback, delete the rest.
ls -1dt releases/*/ | tail -n +$((KEEP + 1)) | xargs -r rm -rf
