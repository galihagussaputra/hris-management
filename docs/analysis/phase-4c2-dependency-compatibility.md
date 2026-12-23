# Phase 4C.2.0 — Dependency Compatibility Audit

- **Status:** BLOCKED (audit prepared; staged remediation/validation not executed)
- **Date:** 2026-12-23
- **Branch/HEAD:** `main` @ `40777681eec83d53ae8a12f7770ac0ae19b75008` (Phase 4C.1 PASS commits present)
- **Scope:** Dependency compatibility audit for Django 6.1.4 preparation. **No Django upgrade performed. No dependency versions changed. No PostgreSQL/Redis changes.**
- **Baseline (Phase 4C.1):** Python 3.14.11, Django 5.2.20 (`Django~=5.2.17`), PostgreSQL 16.16, Redis 7.4.12; full suite 3060 tests, OK (expected failures=1), exit 0 (`/tmp/opencode/phase4c1/full_suite_retry.log`).

## 1. Environment / stop condition

Docker daemon unavailable during this task (`docker.exe info` / `docker.exe compose ps` failed: `failed to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine`). Because Phase 4C.2 requires per-group image rebuilds, targeted regression tests, `pip check`, migration drift checks, and a full sequential backend suite in the Python 3.14.11 container, **staged remediation cannot be safely executed/validated now**. No dependency changes were made.

Unrelated dirty worktree preserved untouched: `docs/analysis/backend-ci-residual-remediation.md` (G2b), 62 G3 mobile entries, `docs/api/route-inventory.tsv`.

## 2. Evidence sources

- Code/usage inspection: `backend/requirements.txt`, settings/URLs/management commands/scheduler/API schema/auth/storage/import-export resources.
- Installed/runtime baseline evidence from Phase 4C.1: `/tmp/opencode/phase4c1/pip_freeze.txt` snapshot not present in current /tmp, but Phase 4C.1 validation recorded actual running versions (Python 3.14.11, Django 5.2.20, psycopg2 2.9.13, drf-yasg 1.21.15, SimpleJWT 5.5.1, spacy 3.8.21, en_core_web_sm 3.8.0, django-apscheduler import OK, django-redis 5.4.0, django-storages 1.14.6, django-import-export 4.4.1, django-model-utils 5.0.0, swapper import OK, gunicorn 23.0.0, whitenoise 6.9.0) and `pip check` clean.
- Official target references (Phase 4C.0, 2026-12-22): Django 6.1.4 release notes (Django Project), Python 3.14.11 (python.org/PSF), DRF docs indicate Django 5.2/6.0/6.1 and Python 3.10-3.15 support line.
- This audit does **not** treat PyPI classifiers as sufficient proof; runtime tests are required before any upgrade claim.

## 3. Compatibility matrix (direct + important transitive)

Legend: **OK** = no known blocker from metadata/docs; **VERIFY** = likely compatible but runtime/use-path validation required; **RISK** = known compatibility/migration concern; **BLOCKER** = cannot claim Django 6.1 readiness before change/proof.

| Package | Declared constraint | Current installed (Phase 4C.1 evidence) | Latest stable candidate (to verify at execution time) | Py3.14 | Django 6.1.4 | Actual usage | Required regression tests | Risk | Recommended action |
|---|---|---:|---:|---|---|---|---|---|---|
| Django | `~=5.2.17` | 5.2.20 | 6.1.4 (verified 2026-12-22) | OK (target) | target | Core framework/settings/ORM/migrations/admin/auth/middleware | full suite, check, makemigrations, admin/auth/API/scheduler/storage smoke | RISK | **Do not upgrade in 4C.2.** Plan 4C.3 after blockers cleared. |
| djangorestframework | `==3.18.3` | 3.18.3 | verify latest 3.18.x/3.16+ line | OK (Py3.12-3.15 metadata) | VERIFY (docs list 6.1) | API views/serializers/routers/auth/schema integration | API auth/permissions/pagination/throttling/schema tests | VERIFY | Keep pinned for 4C.2 unless regression; verify under Django 6.1 in 4C.3. |
| djangorestframework-simplejwt | `==5.5.1` | 5.5.1 | verify latest 5.x | VERIFY | VERIFY | JWT auth/refresh/blacklist (`horilla_api/authentication.py`, auth views, settings apps) | login/refresh/blacklist/token expiry/permission tests | RISK | Runtime-test on Py3.14 (done smoke) and Django 6.1 before 4C.3. |
| PyJWT | `==2.15.1` | 2.15.1 (transitive/security pin) | verify latest 2.x security | OK | n/a | JWT signing/verification path | auth/JWT tests, `pip check` | VERIFY | Keep security-pinned; review advisories before change. |
| drf-yasg | `==1.21.15` | 1.21.15 | verify latest 1.21.x or evaluate drf-spectacular migration | VERIFY | RISK | Swagger/ReDoc/schema generator/inspectors (`horilla_api/schema.py`, `urls.py`, docs decorators) | schema generation, swagger/redoc endpoints, API docs smoke | BLOCKER (for Django 6.1 claim) | No removal. Validate on Django 6.1 in isolated env; only replace if proven incompatible with migration plan/tests. |
| django-apscheduler | `==0.7.0` | 0.7.0 (imported) | verify latest (historically low churn) | VERIFY | RISK/BLOCKER | `DjangoJobStore` in `run_scheduler.py`, `DjangoJobExecution` cleanup in `base/scheduler.py`, models in settings/apps | scheduler command, job registration, execution, missed/error logging, history trim, duplicate-run guard | BLOCKER (for Django 6.1 claim) | Do not remove. Validate Django 6.1 compatibility; if incompatible, evaluate maintained fork/replacement with migration for jobstore tables/history. |
| APScheduler | `==3.11.3` | 3.11.3 (transitive/direct) | 3.x latest compatible | VERIFY | n/a | BlockingScheduler/events in `run_scheduler.py` | scheduler startup/shutdown, missed/error listeners | VERIFY | Keep 3.x; avoid APScheduler 4.x rewrite unless required. |
| django-filter | `==26.1` | 26.1 | verify latest | VERIFY | VERIFY | widespread filtersets (`import django_filters`) | list/filter API tests | VERIFY | Keep; verify under Django 6.1. |
| django-cors-headers | `==4.9.0` | 4.9.0 | verify latest 4.x | VERIFY | VERIFY | CORS middleware/settings | CORS/preflight smoke | VERIFY | Low risk. |
| django-import-export | `==4.4.1` | 4.4.1 | verify latest 4.x | VERIFY | RISK | `asset/resources.py`, recruitment cbv/resources usage | admin import/export flows | RISK | Verify admin/resource API under Django 6.1. |
| django-model-utils | `==5.0.0` | 5.0.0 | verify latest | VERIFY | RISK | `notifications/base/models.py` (`Choices`) | notifications/model behavior tests | RISK | Confirm Django 6.1 support; small surface. |
| django-storages | `==1.14.6` | 1.14.6 | verify latest 1.14+ | VERIFY | VERIFY | S3/GCS backends (`horilla_backends*.py`, `storage_backends.py`, settings) | media/storage config smoke (S3/GCS mocked/config) | RISK | Validate with Django storage settings; no prod S3/GCS change. |
| django-redis | `==5.4.0` | 5.4.0 | verify latest 5.x/6.x compatible | VERIFY | RISK | cache backend when `REDIS_URL` set | cache/session/throttle smoke | RISK | Check Django 6.1 support before bump. |
| redis (py) | transitive (8.2.0 observed Phase 4C.0) | 8.2.0 | verify compatible with django-redis | VERIFY | n/a | cache client | cache smoke, `pip check` | VERIFY | Keep compatible pair. |
| psycopg2-binary | `>=2.9.13,<3` | 2.9.13 | 2.9.x latest | VERIFY (cp314 wheel needed) | OK | DB driver | DB connection/migrations/tests | RISK | Keep 2.9.x; evaluate psycopg3 later (out of scope). |
| spacy | `>=3.8.16,<3.9` | 3.8.21 | latest 3.8.x compatible with model | VERIFY (3.14 ok by smoke; 3.15 excluded) | n/a | recruitment NLP (`import spacy` path) | model load + NLP processing test | RISK | Keep <3.9/model-paired; do not remove. |
| en_core_web_sm | pinned URL 3.8.0 | 3.8.0 | matching model for spacy 3.8.x | VERIFY | n/a | recruitment model | load/process smoke | RISK | Keep paired with spacy 3.8.x. |
| numpy | `>=1.26,<3` | 2.5.5 | 2.x latest compatible | VERIFY | n/a | data/reporting deps | import/report tests | RISK | Validate wheel on cp314. |
| pandas | `>=2.1,<4` | 3.1.2 | 3.x latest compatible | VERIFY | n/a | data/reporting deps | import/report tests | RISK | Validate wheel/API. |
| Pillow | `>=13.0.0,<14` | 13.0.0 | 13.x latest | VERIFY | n/a | images/uploads | image/media tests | RISK | Compiled wheel check. |
| lxml | transitive/direct? (installed 6.2.1) | 6.2.1 | 6.x latest | VERIFY | n/a | XML/HTML/PDF paths | relevant import/tests | RISK | Compiled wheel check. |
| PyMuPDF | `>=1.28.2,<2` | 1.28.2 | 1.x latest | VERIFY | n/a | PDF processing | PDF/report tests | RISK | Compiled wheel check. |
| reportlab | `==4.0.9` | 4.0.9 | 4.x latest | VERIFY | n/a | PDF generation | PDF generation tests | RISK | Keep/test; bump only with evidence. |
| xhtml2pdf | `==0.2.17` | 0.2.17 | latest compatible | VERIFY | n/a | PDF generation | PDF generation tests | RISK | Check reportlab/pillow/html5lib chain. |
| cryptography | `>=50.0.0,<51` | 50.0.2 | 50.x/52+ latest secure | VERIFY | n/a | security/TLS/JWT related deps | import/auth/TLS smoke | RISK | Security review before bump; wheel check. |
| gunicorn | `==23.0.0` | 23.0.0 | 23.x latest | VERIFY | n/a | WSGI server | container startup/health | VERIFY | Smoke only. |
| whitenoise | `==6.9.0` | 6.9.0 | 6.x latest | VERIFY | VERIFY | static files middleware | collectstatic/startup | VERIFY | Low risk. |
| django-auditlog | `==3.4.1` | 3.4.1 | 3.x latest | VERIFY | RISK | audit logging | model/admin smoke | RISK | Validate Django 6.1. |
| django-simple-history | `==3.13.0` | 3.13.0 | 3.x/4.x latest | VERIFY | RISK | history tracking | history model/admin smoke | RISK | Validate Django 6.1. |
| django-axes[ipware] | `==8.3.1` | 8.3.1 | 8.x latest | VERIFY | VERIFY | login lockout | auth/login lockout tests | VERIFY | Keep; security-sensitive. |
| swapper | `==1.5.0` | 1.5.0 (imported) | 1.4.x/1.5.x latest | VERIFY | RISK | swappable notification models | migration/model tests | RISK | Do not touch without migration review. |
| python-bidi | `>=0.6.11,<0.7` | 0.6.12 | 0.6.x | VERIFY | n/a | RTL/PDF/text support | PDF/text smoke | VERIFY | Keep range. |
| setuptools | `==84.1.0` | 84.1.0 | latest compatible | OK | n/a | runtime/build hygiene for image scan | image build/import smoke | VERIFY | Keep pinned; security-motivated. |
| requests/urllib3/certifi/sqlparse/tinycss2/bleach/PyYAML etc. | pinned/ranged | as pinned | patched latest | OK/VERIFY | n/a | HTTP/HTML/security/transitive | targeted tests + `pip check` | VERIFY | No unnecessary bumps; keep security fixes. |

## 4. Mandatory high-priority investigations

### A. django-apscheduler (current 0.7.0) — BLOCKER for Django 6.1 claim

**Actual usage (code evidence):** `backend/base/management/commands/run_scheduler.py` imports `DjangoJobStore` and registers jobs with APScheduler `BlockingScheduler`; `backend/base/scheduler.py` trims `django_apscheduler.models.DjangoJobExecution`; settings include `django_apscheduler`; tests cover scheduler job errors/history (`base/tests/test_scheduler_job_errors.py`, `test_trim_scheduler_history.py`).

**Compatibility concern:** package has had slow Django-major support historically; Django 6.1 compatibility must be proven by running scheduler tests and real job-store operations under Django 6.1. PyPI classifier absence is not proof either way.

**Required before 4C.3:** run scheduler command smoke (`--list`), job registration, `DjangoJobStore` read/write, execution/error logging, missed-run logging, history trim, max_instances/coalesce behavior, and DB migration/table compatibility under target Django.

**Replacement path (only if needed):** evaluate `django-apscheduler` maintained fork/version first; if unavailable, evaluate custom APScheduler + Django ORM job table or Celery/beat alternative — but replacement has migration/ops impact and is out of 4C.2 unless explicitly approved.

### B. drf-yasg (current 1.21.15) — BLOCKER for Django 6.1 claim

**Actual usage:** `backend/horilla_api/schema.py` defines custom `SafeFilterInspector`, `ModuleTaggingAutoSchema`, `OrderedTagSchemaGenerator`; `urls.py` exposes swagger/redoc/docs/schema endpoints; auth/docs modules use `drf_yasg` decorators/openapi types.

**Compatibility concern:** drf-yasg has lagged on some Django/DRF internals in past majors; custom inspector/generator increase regression surface.

**Required before 4C.3:** schema generation (`/api/schema/` equivalent swagger json), swagger UI/redoc endpoints, authenticated schema access rules, custom filter inspector behavior for views without queryset, OpenAPI output smoke.

**Replacement path (only if needed):** `drf-spectacular` is common alternative, but requires annotation/settings/URL migration and API-doc contract review; not a drop-in. Do not remove docs.

### C. Other priority packages

- **SimpleJWT 5.5.1 / PyJWT 2.15.1:** verify refresh/blacklist/logout/token rotation on Django 6.1 and Python 3.14; keep security pin discipline.
- **django-import-export 4.4.1:** validate admin import/export resources under Django 6.1.
- **django-redis 5.4.0:** validate cache backend and session/cache interactions.
- **django-storages 1.14.6:** validate default/private media storages and settings shape.
- **django-model-utils 5.0.0 / swapper 1.5.0:** low surface but model/migration sensitive.
- **psycopg2-binary 2.9.13:** Python 3.14 wheel/import already validated; PG19 remains separate rehearsal.
- **spaCy 3.8.21 + en_core_web_sm 3.8.0:** Python 3.14 model load/processing already validated; keep <3.9 and model-paired.
- **cryptography/Pillow/numpy/pandas/lxml/PyMuPDF/reportlab/xhtml2pdf:** compiled wheels validated on Py3.14; retest when touched.

## 5. Proposed staged remediation groups (when Docker available)

1. **Scheduler & job persistence** — django-apscheduler/APScheduler; tests: scheduler command/list, job registry, error logging, trim history, DB jobstore behavior.
2. **REST API & schema** — drf-yasg/DRF/SimpleJWT/PyJWT only if evidence requires; tests: auth login/refresh/logout, permissions, swagger/redoc/schema endpoints.
3. **Admin import/export** — django-import-export; tests: asset/recruitment import/export resources/admin flows.
4. **Cache/storage** — django-redis/django-storages/whitenoise related settings; tests: cache/session, storage backend smoke.
5. **Auth/security** — django-axes/cryptography related only with security evidence.
6. **Documents/scientific** — reportlab/xhtml2pdf/PyMuPDF/Pillow/numpy/pandas/lxml/spacy only as needed.
7. **Remaining transitive/security pins** — requests/urllib3/sqlparse/etc., `pip check`.

Each group must: record baseline, minimal change, image build, targeted tests, migration drift check, full regression impact noted.

## 6. Validation commands required (blocked by unavailable Docker)

- `docker.exe compose build web scheduler`
- `docker.exe compose exec -T web python --version`
- `docker.exe compose exec -T web pip check`
- `docker.exe compose exec -T web python manage.py check --settings=horilla.settings`
- `docker.exe compose exec -T web python manage.py makemigrations --check --dry-run --settings=horilla.settings`
- Targeted per-group tests
- `docker.exe compose exec -T web python manage.py test --verbosity=2 --noinput`

## 7. Recommendation

- **Phase 4C.2 execution:** BLOCKED pending Docker daemon availability.
- **Phase 4C.3:** NOT safe to begin. Django 6.1.4 has not been validated in this codebase; django-apscheduler and drf-yasg remain unresolved Django 6.1 blockers pending runtime proof/replacement plan.
- **Next safe action:** restore Docker Desktop/Linux engine access, rerun this audit with live `pip freeze`/metadata, then execute staged remediation groups with tests.

## 8. Phase 4C.2.1 environment recovery update (2026-12-23)

- **Docker recovery attempt:** still BLOCKED. `docker.exe version` reported client 29.6.1/context `desktop-linux`, but `docker.exe info` / `ps -a` / `volume ls` failed with `open //./pipe/dockerDesktopLinuxEngine: The system cannot find the file specified.` No Docker Desktop process was running (`Get-Process *docker*` empty); `Docker Desktop.exe` binary exists. Classified as engine startup/named-pipe unavailable (Docker Desktop Linux engine not fully started), not an application dependency issue.
- **Existing stack/volumes:** NOT VERIFIED this session (engine unavailable). No containers started, no volumes deleted/recreated, no `docker compose down -v`, no DB replacement.
- **Dependency evidence refresh:** BLOCKED (cannot exec into running Python 3.14.11 container). No `pip freeze`/`pip check`/import checks rerun. Baseline remains Phase 4C.1 validated evidence (Python 3.14.11, Django 5.2.20, pip check clean, 3060 tests pass). No dependency constraints changed.
- **Remediation planning:** recorded in `docs/analysis/phase-4c21-environment-recovery.md` (scheduler/drf-yasg options, smallest-safe-first, rollback/migration notes). Django 6.1 still not upgraded/proven.
