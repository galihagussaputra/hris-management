# Phase 4C.0 — Stack Compatibility Assessment

- **Status:** COMPLETE (audit-only; no stack versions changed)
- **Date:** 2026-12-22
- **Branch/HEAD at audit:** `main` @ `895ce14f42d462cc49b71988fce6323a02f67eca` (local Phase 4B commits present; not pushed)
- **Scope:** Current runtime/dependency/CI/Docker/DB stack assessment for Phase 4C modernization. No production changes. No dependency/runtime upgrades applied.

## 1. Baseline verified (current)

| Component | Current observed | Evidence |
|---|---|---|
| Python | 3.12.16 | `docker compose exec web python --version` |
| Django | 5.2.19 | `docker compose exec web python -c "import django; print(django.__version__)"` |
| PostgreSQL | 16.16 (alpine) | `docker compose exec db psql --version`; compose image `postgres:16-alpine` |
| Redis | 7.4.11 (alpine) | `docker compose exec redis redis-server --version`; compose image `redis:7-alpine` |
| Gunicorn | 23.0.0 | `pip freeze` in web container |
| DRF | 3.18.3 | `pip freeze` |
| SimpleJWT | 5.5.1 | `pip freeze` |
| psycopg driver | psycopg2-binary 2.9.13 | `pip freeze` |
| Full backend suite (Phase 4B code state) | 3060 tests, OK, 1 expected failure, exit 0 | `/tmp/opencode/phase4b/full_suite.log` (same code before commit) |
| Django checks (Phase 4B) | pass | `/tmp/opencode/phase4b/django_check.log` |
| Migration drift (Phase 4B) | no changes detected | `/tmp/opencode/phase4b/makemigrations_check.log` |

## 2. Official target verification (2026-12-22)

| Target | Official latest stable verified | Source | Verification date | Decision |
|---|---|---|---|---|
| Python runtime | 3.14.11 (latest 3.14 patch; 3.15.3 also stable) | python.org downloads/release 3.14.11, PSF blog "Python 3.15.3 and 3.14.11 are out" (2026-12-08), docs.python.org changelog | 2026-12-22 | **Use 3.14.11** per ADR-0002 (accepted). Do not pick 3.15 only because newer. |
| Django | 6.1.4 (latest 6.1 patch) | Django 6.1.4 release notes (docs.djangoproject.com / raw release notes: "December 2, 2026"; PyPI Django 6.1.4) | 2026-12-22 | Candidate target for Phase 4C.3 after dependency gates. |
| PostgreSQL | 19.0 (current major/minor) | postgresql.org release notes/announcement/versioning (released 2026-11-19; supported) | 2026-12-22 | Target only after isolated rehearsal/rollback per ADR-0005. |
| Django REST framework | 3.18.3 installed; PyPI metadata declares Django 5.2/6.0 and Python 3.12-3.15; DRF docs state Django 5.2/6.0/6.1 and Python 3.10-3.15 | djangorestframework.org, PyPI JSON for 3.18.3, DRF release notes | 2026-12-22 | Compatible candidate; still requires runtime regression tests under Django 6.1.4 + Py 3.14.11. |

## 3. Compatibility matrix (requirements / key transitive runtime deps)

Legend: **OK** = no known blocker from metadata/docs; **VERIFY** = likely compatible but runtime/use-path validation required; **RISK** = known compatibility gap or migration concern; **BLOCKER** = cannot upgrade target stack before change.

| Package | Current | Target candidate | Python 3.14.11 | Django 6.1.4 | Status | Action / evidence |
|---|---:|---:|---|---|---|---|
| Django | 5.2.19 | 6.1.4 | OK | n/a | RISK | Major feature upgrade (5.2->6.1). Requires dep blockers cleared, deprecation review, full tests. Django 6.1 supports Py 3.12-3.15. |
| djangorestframework | 3.18.3 | 3.18.3 (or latest stable) | OK | VERIFY | VERIFY | PyPI classifiers include Py3.14/3.15 and Django 6.0; DRF docs list Django 6.1. Validate auth/schema/pagination behavior. |
| djangorestframework-simplejwt | 5.5.1 | 5.5.1 / latest compatible | VERIFY | VERIFY | RISK | Used by auth/JWT blacklist/login. Verify Django 6.1/Py3.14 support and token blacklist migration behavior. |
| drf-yasg | 1.21.15 | 1.21.15 / replacement if needed | VERIFY | RISK | RISK | Used for API schema generation (`drf_yasg` imports in horilla_api). Known to lag Django majors historically; verify schema generation/tests under Django 6.1. |
| django-apscheduler | 0.7.0 | 0.7.0 (no obvious newer) | VERIFY | RISK | BLOCKER (for Django 6.1 until verified/replaced) | Direct runtime import in scheduler management command (`DjangoJobStore`), models/cleanup use. No newer release observed in project history; must verify Django 6.1/Py3.14 or plan replacement. |
| APScheduler | 3.11.3 | 3.x latest compatible | VERIFY | n/a | VERIFY | Scheduler engine; confirm Py3.14 compatibility. |
| django-filter | 26.1 | 26.x latest | VERIFY | VERIFY | VERIFY | Commonly tracks Django/Python; confirm. |
| django-cors-headers | 4.9.0 | latest 4.x | VERIFY | VERIFY | VERIFY | Check Django 6.1/Py3.14 classifier/support. |
| django-environ | 0.14.0 | latest compatible | VERIFY | VERIFY | VERIFY | Pure Python config lib; low risk but verify. |
| django-simple-history | 3.13.0 | latest 3.x | VERIFY | RISK | RISK | Model/history integration; verify Django 6.1 migrations/admin behavior. |
| django-import-export | 4.4.1 | latest 4.x/compatible | VERIFY | RISK | RISK | Used in asset resources; verify Django 6.1 admin/import API. |
| django-model-utils | 5.0.0 | latest compatible | VERIFY | RISK | RISK | Widely used utility; verify Django 6.1 support. |
| django-storages | 1.14.6 | latest 1.14+/1.x | VERIFY | VERIFY | RISK | S3/GCS backends used conditionally; verify with Django 6.1 storage API. |
| django-redis | 5.4.0 | latest 5.x/6.x compatible | VERIFY | RISK | RISK | Cache backend configured when REDIS_URL set. Verify Django 6.1 support and backend settings. |
| django-widget-tweaks | 1.5.1 | latest | VERIFY | VERIFY | VERIFY | Template tags only. |
| django-auditlog | 3.4.1 | latest 3.x | VERIFY | RISK | RISK | Model audit hooks; verify Django 6.1. |
| django-axes[ipware] | 8.3.1 | latest 8.x | VERIFY | VERIFY | VERIFY | Auth lockout; verify middleware/settings with Django 6.1. |
| django-mathfilters | 1.0.0 | latest | VERIFY | VERIFY | VERIFY | Template filter package. |
| django-extensions deps (none explicit) | n/a | n/a | n/a | n/a | OK | Not installed. |
| psycopg2-binary | 2.9.13 | 2.9.x latest / evaluate psycopg3 later | VERIFY | OK | RISK | DB driver; verify Python 3.14 wheels and PG19 compatibility. Major driver switch deferred (high risk). |
| redis (python) | 8.2.0 | 7.x/8.x compatible | VERIFY | n/a | VERIFY | Confirm Django-redis + client compatibility. |
| gunicorn | 23.0.0 | latest 23.x | VERIFY | n/a | VERIFY | WSGI server; smoke boot required. |
| whitenoise | 6.9.0 | latest 6.x | VERIFY | VERIFY | VERIFY | Static serving; check Django 6.1. |
| PyJWT | 2.15.1 | 2.x latest safe | VERIFY | n/a | VERIFY | Security-sensitive transitive/auth dep; keep patched. |
| cryptography | 50.0.0 | latest 50.x/compatible | VERIFY | n/a | RISK | Compiled/native; Python 3.14 wheel availability must be confirmed. |
| pillow | 13.0.0 | 13.x latest | VERIFY | n/a | RISK | Compiled; verify cp314 wheels/system libs. |
| numpy | 2.5.5 | 2.x compatible | VERIFY | n/a | RISK | Compiled; wheel availability for Py3.14. |
| pandas | 3.1.1 | 3.x compatible | VERIFY | n/a | RISK | Compiled; Py3.14 wheels/deps. |
| lxml | 6.2.1 | 6.x compatible | VERIFY | n/a | RISK | Compiled/libxml2/libxslt. |
| PyMuPDF (pymupdf) | 1.28.2 | 1.x compatible | VERIFY | n/a | RISK | Compiled; historical wheel pain (issue noted in requirements). |
| reportlab | 4.0.9 | 4.x latest | VERIFY | n/a | RISK | PDF generation; verify Py3.14. |
| xhtml2pdf | 0.2.17 | latest compatible | VERIFY | n/a | RISK | PDF stack; dependency chain (reportlab/pillow/html5lib). |
| spacy | 3.8.18 | 3.8.x compatible / evaluate | RISK | n/a | BLOCKER (runtime validation) | Recruitment imports spacy at module scope. Requirements comment says spacy declares `<3.15`; Py3.14 likely acceptable but must validate real import/model load. Py3.15 deferred by ADR. |
| en_core_web_sm model | 3.8.0 | matching spacy/model pair | RISK | n/a | RISK | External wheel URL pinned; verify with chosen Python/spacy version. |
| pyzk | 0.9 | 0.9 / alternative | VERIFY | n/a | RISK | Sdist/pure Python but niche biometric integration; runtime test needed. |
| google-* clients | mixed | latest compatible | VERIFY | n/a | VERIFY | Isolated integrations; smoke test needed. |
| sentry-sdk[django] | 2.69.1 | 2.x latest | VERIFY | VERIFY | VERIFY | Observability only; verify Django 6.1 support. |
| swapper | 1.5.0 | latest 1.4.x/1.5.x | VERIFY | RISK | RISK | Used by notification/audit-related swappable models; migration-sensitive. |
| python-bidi | 0.6.12 | 0.6.x | VERIFY | n/a | VERIFY | Pure-ish/packaged; verify wheel. |
| sqlparse | 0.6.1 | 0.6.x | OK | VERIFY | VERIFY | Django dependency floor already satisfied. |
| PyYAML/requests/urllib3/certifi | patched pins | keep patched | OK | n/a | VERIFY | Security-sensitive; do not regress. |

## 4. Runtime import/use evidence (key blockers)

- `django_apscheduler`: `backend/base/management/commands/run_scheduler.py` imports `DjangoJobStore`; settings include `django_apscheduler`; URLs/observability/scheduler cleanup reference `DjangoJob*` models.
- `drf_yasg`: `backend/horilla_api/schema.py`, `docs.py`, `api_views/auth/views.py` import drf_yasg; settings include `drf_yasg`.
- `rest_framework_simplejwt`: auth views/authentication/backends/settings reference SimpleJWT + blacklist app.
- `django_redis`: cache backend in settings (`django_redis.cache.RedisCache`).
- `django-storages`: storage backend modules under `horilla/horilla_backends*.py`, settings add `storages` conditionally.
- `django-import-export`: `asset/resources.py` uses `import_export.resources`.
- `swapper`: installed and used by swappable-model patterns.
- `spacy`/`en_core_web_sm`: requirements pin model wheel; recruitment module imports spaCy at module scope (per requirements comment).

## 5. Infrastructure / CI audit

| Area | Current | Phase 4C impact |
|---|---|---|
| Dockerfile builder/runtime | `python:3.12-slim` both stages | Must change to `python:3.14.11-slim` (or approved 3.14.x digest strategy) in Phase 4C.1. |
| Docker Compose dev | Postgres 16-alpine, Redis 7-alpine, app build from backend Dockerfile | PG19 only in isolated rehearsal; Redis 7 currently fine. |
| Docker Compose prod overlay | Uses same service images/env contract | Keep PG16 until rehearsal passes; no production migration. |
| CI backend workflow | `actions/setup-python` Python 3.12; Postgres 16-alpine; Redis 7-alpine | Must move to Python 3.14.11 in Phase 4C.1; keep DB service aligned with supported baseline/rehearsal matrix. |
| CI mobile workflow | Flutter 3.47.5 stable | No Python/Django impact; do not touch except compatibility need. |
| Backup/restore scripts | **Missing** (`infrastructure/scripts/` has no backup/restore scripts) | BLOCKER for ADR-0005 rehearsal evidence; must create/verify scripts or documented commands before PG19 rehearsal. |
| System/native libs in image | build-essential, libpq-dev, libjpeg-dev, zlib, cairo/pango/gdkpixbuf, xml/xslt, ffi, etc. | Revalidate under Python 3.14 image; needed for Pillow/lxml/reportlab/PyMuPDF/cryptography. |
| Static/media storage | whitenoise + local media volume; optional S3/GCS storages | Verify no Django 6.1 storage setting regressions. |

## 6. Main blockers/risks before implementation

1. **django-apscheduler 0.7.0 Django 6.1 compatibility unknown** (runtime scheduler dependency). Needs proof/replacement plan.
2. **drf-yasg Django 6.1 compatibility risk** (schema generation/import path).
3. **spaCy/model runtime on Python 3.14** must be validated (import-time path).
4. **psycopg2-binary / compiled wheels on Python 3.14 + PostgreSQL 19** must be validated.
5. **No backup/restore scripts in repo**; PG19 rehearsal requires explicit backup/restore procedure and evidence.
6. **G3 mobile worktree is dirty and unvalidated** (pre-existing, unrelated) — do not include in modernization commits.
7. **G2b contains credential-like literal** (`DB_INIT_PASSWORD` example) — do not commit.
8. **Font-license evidence unresolved** (ADR-0006) — blocks distribution claims, not code modernization.

## 7. Recommended Phase 4C sequence (post-4C.0)

- **4C.1 Python 3.14.11 runtime**: Dockerfile + CI + smoke/tests; validate spaCy/wheels.
- **4C.2 Dependency remediation**: isolated groups (auth/schema, scheduler, storage/import/export/utils, compiled deps) with tests per group.
- **4C.3 Django 6.1.4**: after blockers resolved; run checks/makemigrations/full suite/API smoke.
- **4C.4 PostgreSQL 19.0 rehearsal**: isolated compose project/new volume/backup-restore/integrity/rollback.
- **4C.5 Integrated validation**: full suite, Docker/CI, auth/API/mobile contract checks, backup/restore docs.

## 8. Exit criteria for Phase 4C.0

- [x] ADR A-F recorded as accepted with explicit user approval evidence.
- [x] Official target versions verified (Python/Django/PostgreSQL/DRF).
- [x] Current stack and requirements inspected.
- [x] Key runtime usage/imports inspected.
- [x] Compatibility matrix produced.
- [x] Blockers and next controlled stages documented.
- [x] No stack/runtime version changed.

## 9. Stop-condition check

No stop condition triggered for Phase 4C.0 audit itself. Implementation stages must stop if blockers above remain unresolved for that stage (especially apscheduler/drf-yasg/spaCy/backup-restore rehearsal evidence).
