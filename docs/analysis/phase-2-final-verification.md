# Phase 2 Final Verification Report — HRIS Management

Status: verification/evidence consolidation for review. Prepared/updated 2026-11-30. No application-code changes are made by this report. Historical evidence in `docs/testing/test-results.md` remains authoritative; new results were appended there chronologically (§12). This document consolidates the evidence for closure review only.

## 1. Scope and authorization boundary

This report covers only Phase 0–2 foundation/runtime verification and documentation. It does not implement Phase 3A, change API contracts, alter database schemas, rename environment variables, or modify application behavior.

Workstreams are kept separate:

- Phase 2 verification: this document.
- Phase 3A design: `docs/analysis/phase-3a-organization-design.md`.
- Rebranding audit: `docs/analysis/rebranding-audit.md`.

No CI regression fix has been applied. The failing workflow (§5) requires its own authorized change and a fresh green run before CI can be called PASS.

## 2. Repository state at start of verification

| Item | Value |
|---|---|
| Branch | `main` |
| Commit | `9aa554ddacc37d1743ea6638b6ad9e1bc64232f4` |
| Working tree | clean at start; only documentation drafts added during these workstreams |
| Local/remote | `main` and `origin/main` both `9aa554dd` before documentation drafts |
| Origin | `https://github.com/galihagussaputra/hris-management.git` |
| Existing foundation commits | `f4662d10`, `bf416ffb`, `9aa554dd` preserved; no force push, reset, squash, amend, or history rewrite |

Command evidence:

```bash
git branch --show-current
git rev-parse HEAD
git status --short
git rev-parse main origin/main
git log --oneline -5
```

## 3. Verification matrix

Every PASS below has an executed command and recorded output. A CONDITIONAL PASS is never reported as a PASS.

| ID | Check | Command / evidence | Result |
|---|---|---|---|
| F-11 | GitHub authentication and push | `gh auth status`, `gh auth setup-git`, `git ls-remote origin`, `git push -u origin main`, GitHub API | PASS — push created `main`; local and remote matched `9aa554dd`. **This is not a CI result.** |
| F-12 | GitHub Actions status | `gh run list --repo galihagussaputra/hris-management --limit 20`, `gh run view ... --log-failed` | **FAIL** — Backend quality gates failed on `9aa554dd`; Mobile quality gates succeeded. See §5. |
| B-01 | Upstream API suite | `python manage.py test horilla_api --verbosity=1` | PASS — `Ran 150 tests in 151.914s`, `OK` (`/tmp/opencode/baseline-api-tests-2.log`) |
| B-04 | First-party branding tests | `python manage.py test hris_branding --verbosity=1` | PASS — `Ran 19 tests in 25.161s`, `OK` (`/tmp/opencode/branding-tests-runtime.log`) |
| B-08 | Upstream protected-media regression | `python manage.py test base.tests.test_protected_media_hidden_paths --verbosity=1` | PASS — `Ran 2 tests in 1.463s`, `OK` |
| B-03 | Clean-database migration + runtime startup | Docker Compose stack up, `/health/`, `/ready/` | PASS — 329 migrations, `hris_branding.0001_initial... OK`, both endpoints 200 |
| B-06 | Branding runtime behavior | live `/api/v1/branding/config/` and `/login/` | PASS — custom name/theme, generated cache-busted media URLs, login head tags |
| B-07 | Branding persistence across web restart | `docker compose restart web` + API recheck | PASS — byte-identical version-2 payload after restart |
| B-09 | Fresh-volume startup and scheduler ordering | isolated `hris-fresh-check` Compose project | PASS — 329 migrations, branding applied, no `UndefinedTable`, `/ready/` scheduler `ok`, original volumes preserved and stack restored. See §7. |
| A-04 | Backup/restore drill | `scripts/backup_restore_drill.sh` on scratch DB + scratch media volume | PASS — row counts and 6-file media manifest matched |
| F-10 | Compose syntax after fixes | `docker-compose config -q` dev + prod overlay | PASS — exit 0 |
| F-04 | Local Django system check | `python manage.py check` with local development settings | PASS at 2026-11-30 09:43 local (`/tmp/opencode/check-branding.log`). Distinct from the CI failure in §5. |
| — | Full backend suite on PostgreSQL | `python manage.py test` | NOT TESTED |

## 4. Docker build and service startup

- Web image build: `DOCKER_BUILDKIT=0 COMPOSE_DOCKER_CLI_BUILD=0 /usr/libexec/docker/cli-plugins/docker-compose build --no-cache web` exited 0; image `b24807eb9afc`, tagged `hris-management-web:latest`.
- Dev stack (`db`, `redis`, `web`, `scheduler`) started successfully; `db`/`redis`/`web` healthy, `scheduler` running.
- Two runtime defects were found and fixed and are recorded in `bf416ffb`:
  1. `HORILLA_SKIP_RELEASE_TASKS=1` in shared `.env` skipped web release tasks; both Compose files now override it to `0` for **web only**.
  2. Scheduler started before migrations and inherited the web HTTP healthcheck; it now waits for `web: service_healthy` and disables the inherited probe with `test: ["NONE"]`.
- Caveat: the built image predates the final `backend/base/views.py` media-access fix; production must rebuild. Development uses a bind mount, so runtime testing used the corrected source.

## 5. GitHub Actions CI status — FAIL (auth/push success is separate)

### 5.1 Authentication and push: PASS

`gh auth status` showed active account `galihagussaputra` (HTTPS, repo scope); `gh auth setup-git` configured the credential helper; `git push -u origin main` created/updated `main`. Local and `origin/main` were both `9aa554dd` before the documentation drafts. This verifies transport and repository write access only.

### 5.2 Actions workflow results: Backend FAIL, Mobile PASS

Command:

```bash
gh run list --repo galihagussaputra/hris-management --limit 20
```

Observed (latest two runs):

```text
completed success docs: define feature-level Git workflow and record remote sync  Mobile quality gates  main push 46373906819 1m29s 2026-11-30T07:27:52Z
completed failure docs: define feature-level Git workflow and record remote sync  Backend quality gates main push 46373906815 1m21s 2026-11-30T07:27:52Z
completed success fix: verify Phase 2 runtime and close startup/media gaps      Mobile quality gates  main push 46373388389 1m42s 2026-11-30T07:23:48Z
completed failure fix: verify Phase 2 runtime and close startup/media gaps      Backend quality gates main push 46373388387 1m19s 2026-11-30T07:23:48Z
```

Command and failure evidence:

```bash
gh run view 46373906815 --repo galihagussaputra/hris-management --log-failed
```

```text
Django checks and tests  System check  Run python manage.py check
  SECRET_KEY: ci-only-not-a-production-secret
  HORILLA_ENV: test
  DEBUG: 0
Traceback (most recent call last):
  File ".../backend/horilla/settings/base.py", line 681, in <module>
    validate_production_secrets(SECRET_KEY, ALLOWED_HOSTS, DB_INIT_PASSWORD)
  File ".../backend/horilla/settings/security.py", line 65, in validate_production_secrets
    raise ImproperlyConfigured(
django.core.exceptions.ImproperlyConfigured: Horilla production security check failed:
- ALLOWED_HOSTS must be set to your real hostnames in production (not "*" or empty).
- DB_INIT_PASSWORD must be changed from the documented default before running in production.
Process completed with exit code 1.
```

### 5.3 Root cause (source-confirmed)

- `.github/workflows/backend.yml:26-31` sets `HORILLA_ENV: test` and `DEBUG: "0"`; it does **not** set `ALLOWED_HOSTS` or `DB_INIT_PASSWORD`.
- `backend/horilla/settings/base.py:38` reads `HORILLA_ENV`; `:36` reads `ALLOWED_HOSTS` with default `["*"]` (`:23`); `:493-494` defaults `DB_INIT_PASSWORD` to a documented insecure value.
- `backend/horilla/settings/security.py:28-29` returns production mode whenever `DEBUG=False`, regardless of `HORILLA_ENV=test`.
- `backend/horilla/settings/base.py:678-681` calls `validate_production_secrets()`; `security.py:51-62` flags empty/wildcard hosts and the default DB init password; `:64-67` raises `ImproperlyConfigured`.
- The workflow's `System check` step is `.github/workflows/backend.yml:44-45`, so the run stops before migration drift and full test steps execute.
- Local `python manage.py check` PASS (F-04) used different environment settings; it does not contradict the CI failure.

**CI verdict: FAIL.** Do not report CI PASS until the workflow is corrected and a new run succeeds. No fix is included in this documentation-only workstream.

## 6. Database migration and health/readiness

- Clean PostgreSQL 16 database applied **329** migrations including `hris_branding.0001_initial... OK`.
- `showmigrations hris_branding` → `[X] 0001_initial`.
- `makemigrations --check --dry-run` → `No changes detected` locally and inside the web container.
- `GET /health/` → 200 `{"status":"ok","product":"horilla","api":1}`.
- `GET /ready/` → 200 `{"status":"ok","database":"ok","cache":"ok","scheduler":"ok"}`.
- Compatibility note: `product: "horilla"` is an upstream mobile version-probe identifier and is preserved; product-facing identity remains HRIS Management. The rebranding audit evaluates a transition without changing this contract during the audit.

## 7. Fresh-volume startup (B-09) — PASS

Isolated test used Compose project `hris-fresh-check` so original volumes were never reset. The original `hris-management` stack was stopped with `down` (no `-v`) first.

Command (abridged only in the build log output; flags and steps are exact):

```bash
COMPOSE=/usr/libexec/docker/cli-plugins/docker-compose
export DOCKER_BUILDKIT=0
$COMPOSE down                       # original stack, volumes preserved
$COMPOSE -p hris-fresh-check up -d  # fresh DB/media/redis/static volumes
curl -fsS http://localhost:8000/health/
curl -sS  http://localhost:8000/ready/
$COMPOSE -p hris-fresh-check exec -T db psql -U hris_user -At -d hris_management -c 'SELECT count(*) FROM django_migrations;'
$COMPOSE -p hris-fresh-check exec -T web python manage.py showmigrations hris_branding
$COMPOSE -p hris-fresh-check logs scheduler | grep UndefinedTable
$COMPOSE -p hris-fresh-check logs web | grep -E 'Applying hris_branding|Successfully created 13 themes|Starting server'
```

Observed output:

```text
Original volumes before test:
hris-management_media
hris-management_postgres_data
hris-management_redis_data
hris-management_staticfiles

Fresh project services: db/redis healthy, web healthy, scheduler started
/health/ -> {"status": "ok", "product": "horilla", "api": 1} [200]
/ready/  -> {"status": "ok", "database": "ok", "cache": "ok", "scheduler": "missing"} [200]  # first poll
migration count: 329
hris_branding [X] 0001_initial
UndefinedTable NOT FOUND in scheduler logs
web-1 | Applying hris_branding.0001_initial... OK
web-1 | Successfully created 13 themes.
web-1 | Starting server...
```

The first `/ready/` poll reported `scheduler: "missing"` while the scheduler was still registering. Recheck command and output:

```bash
for i in $(seq 1 30); do curl -sS http://localhost:8000/ready/; sleep 2; done
```

```text
{"status": "ok", "database": "ok", "cache": "ok", "scheduler": "ok"}
```

Cleanup and restoration:

```bash
$COMPOSE -p hris-fresh-check down -v          # only isolated volumes
$COMPOSE up -d                               # original stack restored
curl -sS http://localhost:8000/api/v1/branding/config/
curl -sS http://localhost:8000/login/ | grep -E 'theme-color|rel="icon"|apple-touch-icon'
```

```text
hris-fresh-check_* volumes: none after cleanup
hris-management_* volumes: all four still present
original /health/ -> 200 {"status": "ok", "product": "horilla", "api": 1}
original /ready/  -> 200 {"status": "ok", "database": "ok", "cache": "ok", "scheduler": "ok"}
branding payload unchanged: application_name="HRIS Management Runtime Check", theme_color="#456def", version=2, all icon URLs ?v=2
login head: theme-color #456def plus matching 16/32/48/ICO/Apple-touch tags
```

Verdict: **PASS** — fresh volumes applied all migrations, the corrected scheduler ordering eliminated `UndefinedTable`, readiness converged to `scheduler: ok`, and the original data volumes/branding state were restored unchanged.

## 8. Branding persistence evidence

Already verified; not repeated.

Before the version-2 change, the runtime default profile was replaced for verification with:

- `application_name = "HRIS Management Runtime Check"`
- `theme_color = "#123abc"`
- generated `/media/hris_branding/...?v=1` asset URLs.

After changing theme to `#456def`, `version` incremented to 2 and all generated URLs changed to `?v=2`. After `docker compose restart web`, the API payload was byte-identical to the pre-restart version-2 payload. The login page emitted matching `theme-color` and 16/32/48/ICO/Apple-touch tags.

Runtime media finding:

- Generated asset initially returned 302 anonymously / 404 authenticated because `hris_branding/` was not in the upstream protected-media public prefix list.
- Fix: narrow `hris_branding/` prefix added in `backend/base/views.py`, logged in `UPSTREAM.md`, with tests `test_generated_branding_asset_is_public` and `test_hidden_media_remains_protected`.
- After fix: generated asset → 200 `image/png`; `/media/.generated_secret_key` → 404.

## 9. Backup/restore evidence

Already verified; not repeated.

Exact command:

```bash
COMPOSE=/usr/libexec/docker/cli-plugins/docker-compose \
BACKUP_DIR=/tmp/opencode/backup-drill \
./scripts/backup_restore_drill.sh
```

Observed output:

```text
[1/6] Dump live database 'hris_management' (read only)
[2/6] Create scratch database 'hris_restore_drill'
NOTICE:  database "hris_restore_drill" does not exist, skipping
[3/6] Restore dump into scratch database
[4/6] Compare row counts on representative tables
  django_migrations                      source=329 restored=329
  hris_branding_brandingprofile          source=1 restored=1
  employee_employee                      source=0 restored=0
[5/6] Back up and restore media volume into scratch volume
[6/6] Compare media manifests (path + size)
  6 files matched
BACKUP/RESTORE DRILL PASS
```

Scratch database and scratch volume were removed afterwards; live data untouched. Earlier drill failures were fixed in the script (`POSTGRES_USER` role handling and root-owned scratch volume permissions) and are preserved as context in `docs/testing/test-results.md`.

## 10. Remaining blockers and NOT TESTED items

- GitHub Actions Backend quality gates: **FAIL** (§5). Requires a separate authorized regression fix and green re-run.
- Flutter SDK unavailable: `flutter pub get`, `dart format`, `flutter analyze`, `flutter test`, APK/AAB/iOS builds — **NOT TESTED** locally. CI Mobile quality gates success is a separate, remote result and does not replace local evidence.
- Mobile ↔ backend live contract suite — **NOT TESTED** (Phase 4).
- Full browser reload/logout/login/restart walkthrough and design-system tokens — **NOT TESTED / open**.
- Production overlay runtime, TLS edge, monitoring, dependency/security scans — **NOT TESTED** (Phase 6); image rebuild required before production use.
- Full backend suite on PostgreSQL — **NOT TESTED** (only upstream API suite and targeted suites executed).
- Expected warnings recorded, not suppressed: app-initialization DB access `RuntimeWarning`, fresh-DB LDAP warning, and the historical scheduler `UndefinedTable` messages that the corrected ordering has now eliminated on fresh volumes.

## 11. Phase 2 verdict

Core branding and runtime infrastructure: **PASS**, with evidence in `docs/testing/test-results.md` and this report, including the newly completed fresh-volume test (§7).

GitHub Actions: **FAIL** (backend workflow) until the CI environment regression is fixed and a new run succeeds. GitHub authentication/push: **PASS**, but this is not CI success.

Overall Phase 2: **PARTIAL**, not fully PASS, because:

1. Backend CI workflow is failing.
2. Design-system tokens (roadmap item 7) and the full browser/mobile walkthrough (A-03) remain open.

This verdict is intentionally unchanged from the earlier PARTIAL assessment; newly passed checks do not override the unresolved acceptance criteria.

## 12. Evidence-log updates

The following were appended chronologically to `docs/testing/test-results.md` as a new section; historical rows were not edited:

- **F-12** — GitHub Actions status: Backend FAIL / Mobile PASS, with run IDs and failure excerpt.
- **F-13** — Fresh-volume startup under project `hris-fresh-check`, including migration count, endpoints, scheduler log scan, and restoration.
- **F-14** — CI failure root cause with exact source lines.

## 13. Authorization boundary

This report and the related documentation drafts are the only artifacts produced by the Phase 2 verification workstream. No Phase 3A implementation, rebranding implementation, API change, schema change, environment-variable rename, legal/provenance modification, or CI fix is authorized by this report.
