# Production deployment — HRIS Management

Status: Phase 1/6 draft. Commands and settings below are not yet marked PASS; record execution evidence in `docs/testing/test-results.md`.

## 1. Topology

```text
Internet ──TLS──> [edge / load balancer] ──> nginx (container) ──> web (Gunicorn)
                                                  ├── staticfiles volume (read-only)
                                                  ├── /metrics/ denied
                                                  └── /media/ proxied to Django protected view

web ──> PostgreSQL 16 (named volume)
web ──> Redis 7 (password, AOF)
scheduler ──> same DB/Redis; exactly one replica
```

The upstream image is non-root, runs Gunicorn with adaptive workers, has `/health/`, compiles gettext catalogs at build, and generates a persisted random secret if a known insecure default is detected. We override production values through the environment regardless.

## 2. Prerequisites

- Docker Engine 29+ and Compose v2.24+ (`!override` / `!reset` support).
- A TLS termination point: an external load balancer/reverse proxy, or a 443 server block with mounted certificates. Horilla's nginx config listens on port 80 only; this project does **not** ship automatic certificate management.
- DNS names added to `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS` and `CORS_ALLOWED_ORIGINS`.
- Strong, independent values for every secret in `.env`.

## 3. Environment

```bash
cp .env.example .env
# Use a password manager / secret store to generate and inject real values.
# Never commit .env.
```

Required production variables (the overlay fails fast if missing): `SECRET_KEY`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, `CORS_ALLOWED_ORIGINS`, `DATABASE_URL`, `DB_INIT_PASSWORD`, `REDIS_URL`, `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `REDIS_PASSWORD`.

Recommended: `SECURE_SSL_REDIRECT=1` when TLS is terminated at the edge and `X-Forwarded-Proto: https` is passed correctly; otherwise Django will redirect loops. Set `TIME_ZONE=Asia/Jakarta` and `LANGUAGE_CODE=id` unless the tenant requires another locale.

## 4. Start

```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build
docker compose -f docker-compose.yml -f docker-compose.prod.yml ps
docker compose -f docker-compose.yml -f docker-compose.prod.yml logs -f web scheduler
```

The web service publishes `127.0.0.1:8000` only; nginx is the public HTTP entry point. After first boot, open the application and create the first admin using `DB_INIT_PASSWORD`, then rotate it according to the deployment's secret policy.

## 5. Health and observability

| Check | Command / URL | Expected |
|---|---|---|
| Liveness | `curl -f https://<host>/health/` | JSON with `status`, `product`, `api=1`; no release string |
| Readiness | `curl -f https://<host>/ready/` | Database, Redis and scheduler checks pass |
| Metrics | authenticated staff only, blocked at nginx | 200 internally; external request denied |
| Container | `docker compose ps` | web/scheduler/db/redis/nginx healthy or running |

Horilla's readiness probe checks the scheduler through its Django-APScheduler tables. Do not scale `scheduler` beyond one replica: upstream jobs are not idempotent.

## 6. Backups and restore

Back up at minimum:

1. PostgreSQL: `pg_dump` from the `db` container or a scheduled sidecar.
2. Media volume: `media` (branding assets, employee documents).
3. `.env` / secret store: handled outside the repository.

A restore drill on a scratch database and scratch media volume is mandatory before the backup gate can be marked PASS. Document the drill command and result in `docs/testing/test-results.md`; never test a restore directly against production.

`scripts/backup_restore_drill.sh` automates the drill: it dumps the live database read-only, restores into a scratch database, compares row counts on representative tables, archives the media volume, restores it into a scratch volume, compares file manifests and removes the scratch resources. It was executed successfully on 2026-11-30 (A-04). Example:

```bash
COMPOSE="docker compose" ./scripts/backup_restore_drill.sh
```

The web service owns migrations (`HORILLA_SKIP_RELEASE_TASKS=0`); the scheduler skips release tasks, waits for web to be healthy and has the image's web-only healthcheck disabled because `run_scheduler` does not serve HTTP.

## 7. Security checklist

- [ ] Production gate accepts settings (`DEBUG=0`, real secret, explicit hosts).
- [ ] TLS enforced at the edge; HSTS enabled when `SECURE_SSL_REDIRECT=1`.
- [ ] Security headers present; `/metrics/` denied; `/media/` never served directly by nginx.
- [ ] Login rate limit active at nginx (5/min, burst 10) and API `login` throttle at 12/min.
- [ ] CORS origins explicit; credentials disabled for JWT bearer clients.
- [ ] Secrets injected from a secret manager, scanned with gitleaks before release.
- [ ] Dependency scan (pip-audit, Trivy) has no unresolved critical/high finding.
- [ ] Upload validation and SVG sanitization tests pass for branding and documents.
- [ ] Restore drill passed.

## 8. Known limits

- No automatic TLS certificate provisioning is included.
- No signed mobile build/release pipeline exists upstream; add it in CI before app-store distribution.
- Logo/font licence notices for bundled mobile fonts are missing upstream; resolve before release (see `UPSTREAM.md`).
