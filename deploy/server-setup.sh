#!/usr/bin/env bash
# One-time bootstrap of the Debian 13 server. Run as root ON THE SERVER:
#   bash server-setup.sh
# Idempotent: safe to run again. Installs Docker (from Debian's own repository, so it works where
# download.docker.com is unreachable), nginx and certbot, adds swap, and opens only ports 22, 80 and 443.
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
APP_DIR=/opt/lahim

[ "$(id -u)" = 0 ] || { echo "Run as root." >&2; exit 1; }

echo "==> swap (a 1 GB machine needs it for image loads and as a safety margin)"
if [ -z "$(swapon --show --noheadings)" ]; then
  fallocate -l 2G /swapfile
  chmod 600 /swapfile
  mkswap /swapfile
  swapon /swapfile
  grep -q '^/swapfile ' /etc/fstab || echo '/swapfile none swap sw 0 0' >> /etc/fstab
fi
printf 'vm.swappiness=10\n' > /etc/sysctl.d/99-lahim.conf
sysctl -q --system >/dev/null

echo "==> packages"
apt-get update -qq
apt-get install -y -qq --no-install-recommends ca-certificates curl nginx ufw certbot python3-certbot-nginx docker.io docker-cli docker-compose
docker compose version >/dev/null 2>&1 || { echo "docker compose plugin missing after install." >&2; exit 1; }

echo "==> docker log rotation"
if [ ! -f /etc/docker/daemon.json ]; then
  mkdir -p /etc/docker
  printf '{"log-driver": "json-file", "log-opts": {"max-size": "10m", "max-file": "3"}}\n' > /etc/docker/daemon.json
fi
systemctl enable --now docker
systemctl restart docker

echo "==> app directory"
mkdir -p "$APP_DIR/data" "$APP_DIR/nginx"

echo "==> nginx: drop the stock site, keep the service on"
rm -f /etc/nginx/sites-enabled/default
systemctl enable --now nginx

echo "==> firewall (ssh port is read from sshd so the session is not cut)"
SSH_PORT="$(sshd -T 2>/dev/null | awk '/^port /{print $2; exit}')"
SSH_PORT="${SSH_PORT:-22}"
ufw allow "$SSH_PORT"/tcp >/dev/null
ufw allow 80/tcp >/dev/null
ufw allow 443/tcp >/dev/null
ufw --force enable >/dev/null

if [ "${HARDEN_SSH:-0}" = 1 ]; then
  echo "==> ssh: key login only (run this only after key login is verified)"
  printf 'PasswordAuthentication no\nPermitRootLogin prohibit-password\n' > /etc/ssh/sshd_config.d/10-lahim.conf
  sshd -t && systemctl reload ssh
fi

echo "OK: $(docker --version), nginx $(nginx -v 2>&1 | cut -d/ -f2), swap $(free -m | awk '/Swap/{print $2}') MB"
