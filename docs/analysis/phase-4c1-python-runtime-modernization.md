# Phase 4C.1 — Python 3.14.11 Runtime Modernization

- **Final verdict:** PASS (runtime modernization and all mandatory gates validated; see Sections 2, 10, 11, 15)
- **Date:** 2026-12-22
- **Repository:** `/mnt/d/docker/hris-management`
- **Branch/HEAD at task start:** `main` @ `03d1b9485f4a4f9c48ceba7c8a8762f3c6df359f` (`docs(phase-4c): add stack compatibility assessment`), `origin/main` aligned (`0 0`)
- **Authoritative decisions:** ADR-0002 (Python 3.14.11), ADR-0003 (staged dependency modernization), ADR-0004 (internal legacy namespace preservation), ADR-0001 (API/mobile identity compatibility), ADR-0005 (PG19 rehearsal-gated, not started), ADR-0006 (attribution preserved)
- **Scope boundary:** Python runtime only. Django stays 5.2.x; PostgreSQL stays 16; Redis stays 7; no Phase 4C.2/4C.3/4C.4/4C.5; no Phase 4D; no release-readiness claim.

---

## 1. Objective and scope

Upgrade the Python runtime from the verified baseline **Python 3.12.16** to the approved target **Python 3.14.11** consistently across Docker development, production image configuration, and backend CI, without changing Django, PostgreSQL, Redis, migrations, internal namespaces, API/mobile contracts, or legal notices.

## 2. Original FAIL verdict and reason (preserved history)

The initial implementation attempt produced a **FAIL (validation-incomplete)** verdict:

- Fresh Python 3.14.11 image build (`docker.exe compose build web scheduler`) succeeded.
- Isolated compatibility checks passed: Python 3.14.11, native imports, spaCy/model load and processing, `manage.py check`, `makemigrations --check --dry-run`.
- **Blocker:** after recreating `web`/`scheduler` against the new image, `db`/`redis` were not running and `web` could not become healthy. The local `postgres:16-alpine` image was missing and the Docker Hub pull initially failed with `net/http: TLS handshake timeout` while fetching an anonymous registry token.
- Because the full DB-backed suite, dev/prod startup, and targeted tests could not be executed, **no PASS commit was created** in the first attempt.

## 3. Git baseline and worktree status

- Branch `main`, HEAD `03d1b948`, `origin/main` aligned (`0 0`) at both the initial attempt and recovery.
- Pre-existing unrelated dirty files preserved untouched throughout (never staged, reverted, restored, or modified):
  - `docs/analysis/backend-ci-residual-remediation.md` (G2b, deferred; credential-like literal)
  - 62 G3 mobile entries (`mobile/horilla_mobile/devtools_options.yaml` + 61 modified `mobile/horilla_mobile/**`)
  - `docs/api/route-inventory.tsv` (unrelated modified file observed during the session)
- No destructive git commands (`reset`, `clean`, `restore`, `stash`, `rebase`, `amend`, `squash`, force-push); no `git add .`/`-A`; no push.

## 4. Previous and new Python runtime versions

| Surface | Before | After |
|---|---|---|
| `backend/Dockerfile` builder + production | `python:3.12-slim` | `python:3.14.11-slim` |
| `.github/workflows/backend.yml` `setup-python` | `"3.12"` | `"3.14.11"` |
| Running `web`/`scheduler` containers | Python 3.12.16 | **Python 3.14.11** |
| `backend/pyproject.toml` Ruff target | `py312` | `py314` |
| `backend/requirements.txt` support note | 3.12, 3.13, 3.14 | 3.14.11 target (3.12/3.13 may still work) |

Explicit pinned image tags used; no floating `python:3.14` tag. PostgreSQL (`postgres:16-alpine`) and Redis (`redis:7-alpine`) unchanged.

## 5. Files changed (Phase 4C.1 implementation)

1. `backend/Dockerfile` — builder and production images to `python:3.14.11-slim`; updated matching comment path to `/usr/local/lib/python3.14/site-packages`.
2. `.github/workflows/backend.yml` — `python-version: "3.14.11"`.
3. `backend/pyproject.toml` — `tool.ruff.target-version = "py314"`.
4. `backend/requirements.txt` — comment updated to declare 3.14.11 target runtime (no dependency version constraints changed).
5. `docs/deployment/development-setup.md` — host Python version guidance to 3.14.11.
6. `backend/docker/dockerhub/README.md` — image details base to `python:3.14.11-slim`.
7. `docs/analysis/phase-4c1-python-runtime-modernization.md` — this report.
8. `docs/analysis/phase-4c-progress.md` — stage status update.

No migration, Django app, namespace, settings, URL, API contract, legal notice, or dependency pin was changed.

## 6. Docker and CI changes / environment recovery findings

**Diagnosis (before recovery):** `postgres:16-alpine` was absent from the local image cache; `hris-management-web-1` had been recreated with `hris-management-web` (Py3.14.11) and repeatedly failed `/health/` because `db` hostname was unreachable. `docker compose up -d db redis` failed on `failed to authorize: failed to fetch anonymous token ... net/http: TLS handshake timeout`. This was a registry connectivity/image availability problem, not database corruption.

**Recovery (evidence):**
- `docker.exe pull postgres:16-alpine` succeeded (`Digest: sha256:e7642ac3e515e24afb33f63eb6a21f3326e4c0ae6110129f5ef206ee48502c93`).
- `docker.exe compose up -d db redis` -> both healthy.
- `docker.exe compose up -d --no-deps web scheduler` -> `web` became healthy, `scheduler` started.
- Final compose state: `db` (`postgres:16-alpine`, healthy), `redis` (`redis:7-alpine`, healthy), `web` (`hris-management-web`, healthy, 8000/tcp), `scheduler` (`hris-management-scheduler`, up).
- Existing named volumes preserved (no `down -v`, no volume deletion/recreation): `hris-management_postgres_data`, `hris-management_redis_data`, `hris-management_media`, `hris-management_staticfiles` (all created `2026-12-22T03:22:13Z`).
- Disposable test artifacts only: an orphaned `python manage.py test` process from the cancelled suite (PID 19919) was terminated and the disposable `test_hris_management` test database was dropped. Production/data database `hris_management` was untouched; final DB list: `hris_management`, `postgres`, `template0`, `template1`.
- CI remains defined for Python 3.14.11 with `postgres:16-alpine` and `redis:7-alpine` services; GitHub Actions itself was not executed locally.

## 7. Dependency compatibility results (in running Python 3.14.11 web container)

- `python --version`: **Python 3.14.11**
- Installed Django: **5.2.20** (`pip show Django`, `importlib.metadata.version('Django')`), located in `/opt/venv/lib/python3.14/site-packages`.
  - **Patch-version investigation:** `backend/requirements.txt` line 29 declares `Django~=5.2.17`, which permits compatible `5.2.x` patch releases (`>=5.2.17, ==5.2.*`). The fresh Python 3.14.11 image build resolved the latest 5.2 patch, **5.2.20**, by normal pip dependency resolution. No Django 6.x is installed, and no dependency constraint was changed to force a version. The historical observed runtime was 5.2.19; 5.2.20 is within the same 5.2 series and the declared constraint, so it is documented rather than downgraded.
- `pip check`: **No broken requirements found**.
- Key packages confirmed loaded: `psycopg2 2.9.13`, `cryptography 50.0.2`, `Pillow 13.0.0`, `numpy 2.5.5`, `pandas 3.1.2`, `lxml 6.2.1`, `pymupdf 1.28.2`, `reportlab 4.0.9`, `xhtml2pdf 0.2.17`, `gunicorn 23.0.0`, `whitenoise 6.9.0`, `drf-yasg 1.21.15`, `djangorestframework-simplejwt 5.5.1`, `django-redis 5.4.0`, `django-import-export 4.4.1`, `django-model-utils 5.0.0`, `django-storages 1.14.6`, `django-apscheduler` (import OK), `swapper` (import OK), `rest_framework 3.18.3`.
- Known-risk items (`django-apscheduler==0.7.0`, `drf-yasg==1.21.15`) imported successfully **on Python 3.14.11 / Django 5.2.20**. **Django 6.1 compatibility is NOT claimed**; those remain Phase 4C.2/4C.3 gates.

## 8. Native dependency and spaCy/model validation results

- Native/compiled import test in running container: `psycopg2`, `cryptography`, `PIL`, `numpy`, `pandas`, `lxml`, `pymupdf`, `reportlab`, `xhtml2pdf`, `gunicorn`, `whitenoise` -> **`native-ok`** (no import/build errors).
- spaCy: `spacy 3.8.21`, `en_core_web_sm 3.8.0` installed and imported successfully.
- Model load + representative NLP processing (running container):
  - `spacy.load('en_core_web_sm')` -> meta version `3.8.0`.
  - Sample text `'Python 3.14.11 runtime validation for HRIS recruitment parsing.'` -> entities `[('3.14.11', 'CARDINAL'), ('HRIS', 'ORG')]`.
  - Earlier sample `'Jane Doe worked as Software Engineer at Acme Corp from 2020 to 2024.'` -> `[('Jane Doe', 'PERSON'), ('Acme Corp', 'ORG'), ('2020', 'DATE')]`, 14 tokens.
- **No Python 3.14 incompatibility observed for spaCy/model or compiled dependencies.** No dependency was removed, disabled, or upgraded to force the build.

## 9. Django checks and migration drift (real PostgreSQL 16 / Redis 7)

| Command | Result | Log |
|---|---|---|
| `docker.exe compose exec -T web python manage.py check --settings=horilla.settings` | `System check identified no issues (0 silenced).` EXIT:0 | `/tmp/opencode/phase4c1/django_check_db.log` |
| `docker.exe compose exec -T web python manage.py makemigrations --check --dry-run --settings=horilla.settings` | `No changes detected` EXIT:0 | `/tmp/opencode/phase4c1/makemigrations_check_db.log` |

Both emitted a pre-existing `RuntimeWarning` about DB access during app initialization (not new to 3.14, non-fatal) and normal `axes.apps` INFO log.

## 10. Targeted test results

- Corrected runtime-sensitive targeted run (real DB): `horilla.tests.test_product_identity horilla.tests.test_version_exposed horilla_api.tests.test_health_version horilla_api.tests.test_capabilities base.tests.test_scheduler_job_errors base.tests.test_trim_scheduler_history report.tests.test_report_execution` = **61 tests, OK, EXIT:0** (`/tmp/opencode/phase4c1/targeted_final.log`).
- Earlier scheduler-focused targeted run: `base.tests.test_trim_scheduler_history base.tests.test_scheduler_job_errors` = **7 tests, OK, EXIT:0** (`/tmp/opencode/phase4c1/targeted_tests3.log`).
- Earlier targeted attempts that included non-existent module names (`base.tests.test_scheduler`, `base.tests.test_scheduler_concurrency`, `base.tests.test_scheduler_hardening`) produced `ModuleNotFoundError` loader errors from the selection command; these were selection mistakes, not application regressions, and were corrected to the real module names above.

## 11. Full sequential backend suite results

Command (Compose v2 equivalent of `docker-compose exec -T web ...`, preserving exact test invocation/semantics):

```bash
docker.exe compose exec -T web python manage.py test --verbosity=2 --noinput
```

Result (`/tmp/opencode/phase4c1/full_suite_retry.log`):

- `Ran 3060 tests in 1950.362s`
- `OK (expected failures=1)`
- `EXIT:0`
- Failures: **0**, Errors: **0**, Skipped: **0**, Expected failures: **1**

Comparison with Phase 4B baseline (`/tmp/opencode/phase4b/full_suite.log`): **3060 tests, OK (expected failures=1), exit 0** — exact match; no test-count delta, no skipped/weakened tests.

Behavioral difference observed: Python 3.14 emits a new `SyntaxWarning` for an invalid escape sequence `"\w"` in `app/payroll/tests/test_tax_forms.py:382` (pre-existing source literal). Warning only; all tests pass.

Note on interrupted intermediate runs: the initial full-suite background invocation was cancelled by a server restart while an orphaned test process kept running; that process and its disposable `test_hris_management` DB were cleaned up before the clean retry above. No application data volume was touched.

## 12. Development and production Docker validation

**Development (`docker-compose.yml`):**
- `web`, `scheduler`, `db`, `redis` all running on the Python 3.14.11 built images / unchanged PG16 + Redis 7 services; `web` healthy, `db` and `redis` healthy.
- `GET /health/` inside running web container returned `{"status": "ok", "product": "horilla", "api": 1}` — legacy health contract (ADR-0001) preserved.
- `python --version` inside running web container: `Python 3.14.11`.
- Environment variables/secrets were not printed in logs (verified via logs inspection; no secret exposure).

**Production overlay (`docker-compose.yml` + `docker-compose.prod.yml`):**
- `docker.exe compose -f docker-compose.yml -f docker-compose.prod.yml config --images` resolves `hris-management-web`, `hris-management-scheduler`, `postgres:16-alpine`, `redis:7-alpine`, `nginx:alpine`.
- `web` and `scheduler` in the production overlay build from `backend/Dockerfile` (no separate Python version pin), whose final `production` stage is `python:3.14.11-slim` and is the same image running healthy in the dev stack.
- No production deployment was performed; external production secrets/infrastructure were not available locally, so a live production-overlay deployment is **NOT VERIFIED** (config + production-stage image verified, not live prod startup with external infra).

## 13. Known blockers and deferred items

- **Phase 4C.2/4C.3 (not started):** Django 6.1 compatibility of `django-apscheduler==0.7.0`, `drf-yasg==1.21.15`, and other dependencies remains unverified. Python 3.14 success does not establish Django 6.1 compatibility.
- **Phase 4C.4 (not started):** PostgreSQL 19 rehearsal blocked by missing backup/restore scripts/procedure and isolated rehearsal evidence; no production DB migration.
- **Distribution/legal (ADR-0006):** font-license evidence for Plus Jakarta Sans / JetBrains Mono unresolved; no distribution compliance claim.
- **Process/deferred worktree:** G2b credential-like literal needs redaction/owner decision; G3 mobile changes (62 entries) remain unvalidated and untouched; `docs/api/route-inventory.tsv` untouched.
- **Production live startup:** NOT VERIFIED (no production deployment/secrets).
- **Python 3.14 `SyntaxWarning`** in `app/payroll/tests/test_tax_forms.py:382`: non-blocking; can be cleaned up in a separate maintenance change if desired.

## 14. Rollback procedure (Python 3.12 recoverable)

Exact files changed for the 4C.1 runtime implementation: `.github/workflows/backend.yml`, `backend/Dockerfile`, `backend/pyproject.toml`, `backend/requirements.txt`, `docs/deployment/development-setup.md`, `backend/docker/dockerhub/README.md` (plus the two Phase 4C.1 docs).

Previous runtime configuration:
- `backend/Dockerfile`: `FROM python:3.12-slim AS builder` and `FROM python:3.12-slim AS production`, comment path `/usr/local/lib/python3.12/site-packages`.
- `.github/workflows/backend.yml`: `python-version: "3.12"`.
- `backend/pyproject.toml`: `target-version = "py312"`.
- `backend/requirements.txt`: `# Supported Python: 3.12, 3.13, 3.14.  Requires pip 21.3 or newer.`
- `docs/deployment/development-setup.md` and `backend/docker/dockerhub/README.md`: Python 3.12 references.

To revert **only Phase 4C.1**: reverse the Phase 4C.1 commits in new corrective commits (no history rewrite), restore those six file paths to their `03d1b948` versions, rebuild `docker.exe compose build web scheduler`, and recreate `web`/`scheduler` without touching named volumes. Old Python 3.12 image tags (`hris-management-web`, `hris-management-scheduler` prior layers) and all existing named volumes are retained (no `docker system prune`, no `down -v`, no volume deletion). PostgreSQL data volumes (`hris-management_postgres_data`) and migration history were not changed by this stage (`makemigrations --check --dry-run`: no changes detected; no migration files modified).

## 15. Commit references

- Implementation commit: `6307e0f5` — `feat(runtime): modernize Python runtime to 3.14.11` (6 explicit paths; G2b/G3/`docs/api/route-inventory.tsv` excluded).
- Evidence/doc commit: `docs(phase-4c): record Phase 4C.1 Python 3.14.11 validation` (this report + `docs/analysis/phase-4c-progress.md`; explicit paths only; no push).

## 16. Final verdict

**PASS for Phase 4C.1 (Python 3.14.11 runtime modernization).** Evidence: Python 3.14.11 active in restored dev stack, full dependency/native/spaCy model validation, Django checks and migration-drift clean, targeted tests plus full sequential suite **3060 tests / OK (expected failures=1) / exit 0**, legacy health contract preserved, PG16/Redis 7 unchanged, named volumes preserved. No Django 6.1, PostgreSQL 19, Redis major upgrade, API/mobile contract change, migration rewrite, attribution removal, Phase 4C.2, or Phase 4D work performed. **Phase 4C.2 is eligible to begin as a separate controlled stage**, subject to its own Phase 4C.0 blocker gates; release readiness is not claimed.
