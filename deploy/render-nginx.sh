#!/usr/bin/env bash
# Runs ON THE SERVER (shipped and called by deploy.sh): render the nginx site for the current state and reload.
#   bash /opt/lahim/nginx/render-nginx.sh <domain | _>
set -euo pipefail
DOMAIN="${1:?usage: render-nginx.sh <domain|_>}"
DIR=/opt/lahim/nginx
OUT="$(mktemp)"
cp "$DIR/lahim.conf.template" "$OUT"
drop() { sed -i "/^# $1-BEGIN/,/^# $1-END/d" "$OUT"; }

if [ "$DOMAIN" = "_" ]; then
  drop CATCHALL; drop HTTP-REDIRECT; drop TLS
  sed -i 's/listen \(\[::\]:\)\?80;/listen \180 default_server;/' "$OUT"
elif [ -f "/etc/letsencrypt/live/$DOMAIN/fullchain.pem" ]; then
  drop HTTP-APP
else
  drop TLS-CATCHALL; drop HTTP-REDIRECT; drop TLS
fi
sed -i "s/__DOMAIN__/$DOMAIN/g" "$OUT"

install -m 644 "$DIR/lahim-app.conf" /etc/nginx/snippets/lahim-app.conf
install -m 644 "$OUT" /etc/nginx/sites-available/lahim.conf
rm -f "$OUT"
ln -sf /etc/nginx/sites-available/lahim.conf /etc/nginx/sites-enabled/lahim.conf
nginx -t
systemctl reload nginx
if [ -f "/etc/letsencrypt/live/$DOMAIN/fullchain.pem" ]; then echo "nginx: HTTPS on for $DOMAIN"; else echo "nginx: HTTP only for $DOMAIN"; fi
