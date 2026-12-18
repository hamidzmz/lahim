#!/usr/bin/env bash
# Deploy Lahim to the server. Run on the workstation from anywhere in the repository (Git Bash on Windows):
#   LAHIM_SERVER=root@<server-ip> bash deploy/deploy.sh
# Optional: LAHIM_DOMAIN=lahim.example.ir (default: answer on the bare IP), LAHIM_SSH_KEY=~/.ssh/lahim_deploy,
#           LAHIM_DB=<path to the real data/parts.db> (needed when the checkout holds only the Git LFS pointer),
#           ALLOW_DIRTY=1 (skip the clean-tree check, for a dry run only).
# Builds both images here, ships them over ssh (no registry), swaps the database snapshot if it changed,
# restarts the stack, reloads nginx and smoke-tests. Never prunes volumes (S4).
set -euo pipefail

: "${LAHIM_SERVER:?set LAHIM_SERVER=user@host}"
KEY="${LAHIM_SSH_KEY:-$HOME/.ssh/lahim_deploy}"
DOMAIN="${LAHIM_DOMAIN:-_}"
DB="${LAHIM_DB:-data/parts.db}"
APP_DIR=/opt/lahim
SSH=(ssh -i "$KEY" -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new "$LAHIM_SERVER")
SCP=(scp -i "$KEY" -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new)

cd "$(git rev-parse --show-toplevel)"

# S4: deploy from a clean, committed tree so the image tag names exactly what runs.
if [ "${ALLOW_DIRTY:-0}" != 1 ] && [ -n "$(git status --porcelain)" ]; then
  echo "Working tree is not clean. Commit first (or ALLOW_DIRTY=1 for a dry run)." >&2; exit 1
fi
TAG="$(git rev-parse --short=10 HEAD)"

# The snapshot must be the real file, not the Git LFS pointer (about 130 bytes).
DB_SIZE="$(wc -c < "$DB" | tr -d ' ')"
if [ "$DB_SIZE" -lt 10000000 ]; then
  echo "$DB is $DB_SIZE bytes: that is the LFS pointer. Run 'git lfs pull' or set LAHIM_DB to the real file." >&2; exit 1
fi

# The snapshot is in WAL mode, and SQLite cannot open a WAL database from a read-only mount (it must create a
# -shm file next to it): the API fails with "unable to open database file". Ship a copy switched to the
# rollback journal: same data pages, only the file header changes. The hash below is of the shipped copy.
SHIP_DB="data/parts.ship.db"   # git-ignored (data/*.db)
trap 'rm -f "$SHIP_DB"' EXIT
cp "$DB" "$SHIP_DB"
python -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1]); print('journal_mode:', c.execute('PRAGMA journal_mode=DELETE').fetchone()[0]); c.close()" "$SHIP_DB"
DB_SHA="$(sha256sum "$SHIP_DB" | cut -d' ' -f1)"

docker info >/dev/null 2>&1 || { echo "Docker is not running on this machine." >&2; exit 1; }
"${SSH[@]}" true || { echo "Cannot reach $LAHIM_SERVER with key $KEY." >&2; exit 1; }

echo "==> build lahim-api:$TAG and lahim-web:$TAG (linux/amd64)"
docker build --platform linux/amd64 -t "lahim-api:$TAG" .
docker build --platform linux/amd64 -t "lahim-web:$TAG" ./web

echo "==> ship images"
docker save "lahim-api:$TAG" "lahim-web:$TAG" | gzip -1 | "${SSH[@]}" 'gunzip | docker load'

echo "==> config files"
"${SCP[@]}" deploy/docker-compose.prod.yml "$LAHIM_SERVER:$APP_DIR/docker-compose.yml"
"${SCP[@]}" deploy/nginx/lahim.conf.template "$LAHIM_SERVER:$APP_DIR/nginx/lahim.conf.template"
# .env holds no secrets: image tag, domain, CORS origin.
if [ "$DOMAIN" = "_" ]; then CORS="*"; else CORS="https://$DOMAIN"; fi
"${SSH[@]}" "printf 'LAHIM_TAG=%s\nDOMAIN=%s\nPARTSCAN_CORS=%s\n' '$TAG' '$DOMAIN' '$CORS' > $APP_DIR/.env"

echo "==> database snapshot"
REMOTE_SHA="$("${SSH[@]}" "sha256sum $APP_DIR/data/parts.db 2>/dev/null | cut -d' ' -f1" || true)"
DB_CHANGED=0
if [ "$REMOTE_SHA" != "$DB_SHA" ]; then
  "${SCP[@]}" "$SHIP_DB" "$LAHIM_SERVER:$APP_DIR/data/parts.db.new"
  "${SSH[@]}" "echo '$DB_SHA  $APP_DIR/data/parts.db.new' | sha256sum -c - && mv $APP_DIR/data/parts.db.new $APP_DIR/data/parts.db"
  DB_CHANGED=1
else
  echo "unchanged ($DB_SHA)"
fi

echo "==> start stack"
"${SSH[@]}" "cd $APP_DIR && docker compose up -d --remove-orphans"
if [ "$DB_CHANGED" = 1 ]; then "${SSH[@]}" "cd $APP_DIR && docker compose restart api"; fi

echo "==> nginx"
# Without a domain the app answers on the bare IP (default_server); with one, a catch-all returns 444 for other names.
if [ "$DOMAIN" = "_" ]; then
  RENDER="sed -e '/CATCHALL-BEGIN/,/CATCHALL-END/d' -e 's/listen \\(\\[::\\]:\\)\\?80;/listen \\180 default_server;/' -e 's/__DOMAIN__/_/g'"
  HOSTHDR="localhost"
else
  RENDER="sed 's/__DOMAIN__/$DOMAIN/g'"
  HOSTHDR="$DOMAIN"
fi
"${SSH[@]}" "$RENDER $APP_DIR/nginx/lahim.conf.template > /etc/nginx/sites-available/lahim.conf \
  && ln -sf /etc/nginx/sites-available/lahim.conf /etc/nginx/sites-enabled/lahim.conf \
  && nginx -t && systemctl reload nginx"

echo "==> wait for health"
"${SSH[@]}" "for i in \$(seq 1 30); do curl -fsS -H 'Host: $HOSTHDR' http://127.0.0.1/api/health >/dev/null 2>&1 && exit 0; sleep 2; done; exit 1" \
  || { echo "Health check failed. Look at: ssh in, cd $APP_DIR, docker compose logs --tail 50" >&2; exit 1; }
"${SSH[@]}" "curl -fsS -H 'Host: $HOSTHDR' -o /dev/null -w 'home page: HTTP %{http_code}\n' http://127.0.0.1/"

echo "==> record what runs (S4)"
"${SSH[@]}" "{ date -u +%FT%TZ; docker image inspect --format '{{.RepoTags}} {{.Id}}' lahim-api:$TAG lahim-web:$TAG; echo \"db sha256 $DB_SHA\"; } >> $APP_DIR/deploy.log; tail -4 $APP_DIR/deploy.log"
"${SSH[@]}" 'docker image prune -f >/dev/null'   # dangling layers only; never volumes, never -a
echo "Deployed $TAG."
