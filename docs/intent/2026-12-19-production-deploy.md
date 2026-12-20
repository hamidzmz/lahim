# Intent: Deploy Lahim to a single Debian server behind nginx

- **Date**: 2026-12-19
- **Author**: Claude (desktop session)
- **Branch**: `claude/deploy-nginx-docker-74b5c4`
- **Status**: Implemented, deployment to the server in progress
- **Authorized-By**: the Product Owner (the user)
- **Authorization Evidence**: chat of 2026-12-19: "let's deploy the project on this server using nginx and docker and docker compose", followed by "run everything I authorize that enter the server and setup the project please".

## 1. Intent

- **Capability**: reviewers can open Lahim on the internet at a subdomain of the owner's domain, instead of only on the owner's workstation.
- **Users**: Torob reviewers and recruiters; later, real technicians.
- **Target**: one Debian 13 server with 1 GB RAM, 1 vCPU and 25 GB disk, in an Iranian data centre. Docker Hub and the Debian mirrors may be slow or unreachable from Iranian networks, so images are built on the workstation and shipped over ssh. The server never builds.
- **Out of scope here**: the CDN, the TLS certificate and the final domain name. They follow once DNS is live.

## 2. Applicable Laws

- [x] **L6 / L7**: the database stays an offline snapshot mounted read-only (`./data:/data:ro`); no job runs on the server.
- [x] **L9**: only 22, 80 and 443 are open; both containers listen on 127.0.0.1; nginx adds the security headers the web app lacks, caps the BOM upload body at 6 MB (the API's own cap is 5 MB) and rate-limits `/api/`.
- [x] **L11**: a health check on the API container and a smoke test in the deploy script.
- [x] **S2**: no secret is stored in the repository. Access uses a dedicated ssh key; the `.env` on the server holds the image tag, domain and CORS origin only.
- [x] **S4**: deploy from a clean committed tree, tag images with the commit, record image ids and the database hash on the server in `deploy.log`. No `prune -a`, no `down -v`; the `img_cache` volume and `data/parts.db` are left alone.
- [x] **S5**: this record and the `plan.md` entry.

## 3. Reused Mechanisms

The existing `Dockerfile`, `web/Dockerfile` and `docker-compose.yml`; the Next.js `standalone` output; the `/api/health` endpoint.

## 4. REUSE vs EXTEND

- **EXTEND**: `deploy/` (production compose file, nginx template, server bootstrap, deploy script). The existing development compose file stays as it is.
- **EXTEND (small)**: the API image no longer installs `curl` with `apt-get`; its health check, and both compose files' health checks, use Python. Reason: the Debian mirror hung during the build from this network. No behaviour change.
- **EXTEND (small)**: `.dockerignore` excludes `graft`, `graphify-out`, `artifacts`, `deploy` and `docs` from the API build context.

## 5. Blast Radius

No application code, schema or API change. A new public surface: the server's nginx. The second domain records (`@`, `www`, `*`) point at the same server, so the nginx catch-all returns 444 for every name except the Lahim subdomain.
