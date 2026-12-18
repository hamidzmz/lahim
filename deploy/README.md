# Deploying Lahim

Target: one Debian 13 server (1 GB RAM, 1 vCPU), host nginx in front of two Docker containers.

```text
browser -> nginx :80/:443 -+-> /api/*  -> api container  127.0.0.1:8000  (FastAPI, database read-only)
                           +-> /       -> web container  127.0.0.1:3000  (Next.js standalone)
```

Images are built on the workstation and loaded on the server with `docker save | ssh | docker load`, so the
server never builds and never pulls from Docker Hub.

## One-time setup

1. Create a deploy key on the workstation and install its public key on the server (one password entry, done by the owner):
   `ssh-keygen -t ed25519 -f ~/.ssh/lahim_deploy` then append `lahim_deploy.pub` to `/root/.ssh/authorized_keys`.
2. On the server, as root: `bash deploy/server-setup.sh` (swap, Docker, nginx, certbot, firewall).
   Set `HARDEN_SSH=1` once key login is verified to turn password login off.

## Every deploy

From the repository root, on a clean committed tree, with Docker Desktop running and the real `data/parts.db`
(not the Git LFS pointer):

```bash
LAHIM_SERVER=root@<server-ip> LAHIM_DOMAIN=lahim.example.ir bash deploy/deploy.sh
```

Leave `LAHIM_DOMAIN` unset to answer on the bare IP. Set `LAHIM_DB` to the real snapshot when the checkout holds only the pointer.
The script builds both images tagged with the commit, ships them, swaps the snapshot only if its SHA-256 changed,
restarts the stack, reloads nginx, smoke-tests and appends the image ids and database hash to `/opt/lahim/deploy.log`.

## Checks on the server

```bash
cd /opt/lahim && docker compose ps && docker compose logs --tail 50
curl -fsS -H 'Host: <domain>' http://127.0.0.1/api/health
tail /opt/lahim/deploy.log
```

## Never

`docker system prune -a`, `docker compose down -v`, or removing the `img_cache` volume or `/opt/lahim/data/parts.db` by accident (S4).
