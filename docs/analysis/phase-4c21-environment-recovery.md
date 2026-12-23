# Phase 4C.2.1 — Docker Recovery & Dependency Remediation Planning

- **Status:** BLOCKED (Docker Desktop Linux engine unavailable; no dependency changes)
- **Date:** 2026-12-23
- **Branch/HEAD:** `main` @ `4fd25391` (`docs(phase-4c): record Phase 4C.2 audit status`)
- **Scope:** Environment recovery evidence + remediation planning only. No Django upgrade. No dependency/version changes. No PG/Redis changes.

## 1. Git safety / baseline

- `git status --short`: only pre-existing unrelated dirty files (`docs/analysis/backend-ci-residual-remediation.md` G2b, 62 G3 mobile entries under `mobile/horilla_mobile/**` including `devtools_options.yaml`, and `docs/api/route-inventory.tsv`). All preserved untouched.
- No destructive git commands. No `git add .`/`-A`. No push.

## 2. Docker Desktop recovery inspection

| Check | Result |
|---|---|
| `docker.exe version` | Client 29.6.1, API 1.55, context `desktop-linux`; server connection failed |
| `docker.exe info` | `failed to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine; check if the path is correct and if the daemon is running: open //./pipe/dockerDesktopLinuxEngine: The system cannot find the file specified.` |
| `docker.exe context ls` | `default` (npipe docker_engine), `desktop-linux *` (npipe dockerDesktopLinuxEngine) |
| `docker.exe ps -a` / `docker.exe volume ls` | same named-pipe error |
| Windows process check | `powershell.exe Get-Process *docker*` returned no Docker Desktop processes; `Docker Desktop.exe` exists at `C:\Program Files\Docker\Docker\Docker Desktop.exe` |

**Diagnosis:** Docker Desktop application/Linux engine is not fully started (no Docker Desktop process; Linux engine named pipe missing). This is an environment/startup issue, not an application dependency issue.

**Actions not taken (by policy):** no repeated container launches against unavailable engine; no dependency changes to compensate; no volume/container deletion; no DB replacement.

## 3. Existing development environment (not restored)

Expected stack (from compose): PostgreSQL 16 (`postgres:16-alpine`), Redis 7 (`redis:7-alpine`), Python 3.14.11 `web`/`scheduler` images. Existing named volumes expected: `hris-management_postgres_data`, `hris-management_redis_data`, `hris-management_media`, `hris-management_staticfiles`.

**Verification status:** NOT VERIFIED in this session because Docker engine unavailable. No volumes deleted/recreated.

## 4. Dependency evidence refresh (blocked)

Could not run in running Python 3.14.11 container (`pip freeze`, `pip check`, package metadata/import checks) because Docker engine unavailable.

Latest validated runtime evidence (Phase 4C.1, 2026-12-22, `/tmp/opencode/phase4c1/*`): Python 3.14.11, Django 5.2.20, psycopg2 2.9.13, drf-yasg 1.21.15, djangorestframework 3.18.3, djangorestframework-simplejwt 5.5.1, PyJWT 2.15.1, django-apscheduler 0.7.0, APScheduler 3.11.3, django-redis 5.4.0, redis 8.2.0, django-storages 1.14.6, django-import-export 4.4.1, django-model-utils 5.0.0, swapper 1.5.0, spacy 3.8.21, en_core_web_sm 3.8.0, gunicorn 23.0.0, whitenoise 6.9.0, `pip check` clean, full suite 3060/OK/1 expected failure/exit 0.

## 5. Critical blocker planning (code-inspected; runtime Django 6.1 proof pending)

### A. django-apscheduler (`==0.7.0`)

**Existing implementation:** `backend/base/management/commands/run_scheduler.py` uses APScheduler `BlockingScheduler` + `django_apscheduler.jobstores.DjangoJobStore`, registers jobs from `horilla.scheduling.get_registered_jobs()`, sets `max_instances=1`, `coalesce=True`, `replace_existing=True`, handles SIGTERM/SIGINT, logs missed/error events. `backend/base/scheduler.py` trims `django_apscheduler.models.DjangoJobExecution` history (`trim_scheduler_history`). Settings include `django_apscheduler`.

**Evidence gap (not a proven incompatibility):** Django 6.1.4 runtime compatibility not verified in this codebase/session. No official maintainer release note was re-validated in this blocked session.

**Safe options (smallest first):**
1. **Retain 0.7.0** only if Django 6.1.4 + Py3.14.11 runtime proof passes (jobstore CRUD, migrations, run_scheduler `--list`/startup, job execution, missed/error logging, history trim, duplicate-run guard, existing tables preserved).
2. **Upgrade** to a newer maintained django-apscheduler release only if one declares/supports Django 6.1 and passes same tests; verify migration impact on `django_apscheduler_*` tables.
3. **Replace** only if (1)/(2) fail. Candidate directions require separate design: maintained fork, or custom Django ORM jobstore around APScheduler 3.x. Any replacement must preserve persisted job definitions/history semantics and include data migration/rollback plan. Celery/beat is too large/risky for this stage.

**Required tests before any change:** `base.tests.test_scheduler_job_errors`, `base.tests.test_trim_scheduler_history`, scheduler command smoke, job registration/listing, DjangoJob/DjangoJobExecution DB operations, no duplicate overlapping runs.

**Rollback:** revert dependency/code commit; keep `django_apscheduler_*` tables untouched; no destructive migration.

### B. drf-yasg (`==1.21.15`)

**Existing implementation:** `backend/horilla_api/schema.py` custom `SafeFilterInspector`, `ModuleTaggingAutoSchema`, `OrderedTagSchemaGenerator`; `backend/horilla_api/urls.py` exposes `swagger<format>/`, `swagger/`, `redoc/`, `docs/`; schema endpoints permission-gated (`AllowAny` only in DEBUG, else admin).

**Evidence gap:** Django 6.1.4 / DRF 3.18.3 runtime compatibility not verified in this session. Custom inspector/generator increases surface.

**Safe options:**
1. **Retain 1.21.15** if Django 6.1.4 runtime proof passes (schema JSON generation, swagger/redoc UI endpoints, auth/permission behavior, custom filter inspector on views without queryset, module tagging/ordering).
2. **Upgrade** within drf-yasg only if a maintained release has explicit Django 6.1 support and passes same tests.
3. **Replace with drf-spectacular** only if drf-yasg is proven incompatible. This is non-trivial: settings/URLs/schema decorators/custom inspector semantics/OpenAPI output must be migrated; API docs contract needs review. Do not do in 4C.2 without explicit approval.

**Required tests before any change:** schema endpoint smoke, API docs generation/import tests, representative authenticated/anonymous schema access checks, existing API tests touching schema decorators.

**Rollback:** revert package/settings/URL/schema module changes; keep endpoints and OpenAPI behavior unchanged.

## 6. Remediation plan (execution phase 4C.2.2, after Docker recovery)

| Group | Candidate change | Preconditions | Validation |
|---|---|---|---|
| G1 Scheduler/job persistence | No change unless Django 6.1 proof fails; else minimal compatible upgrade/fork | Docker up; live pip metadata; scheduler tests green on 5.2.20 | scheduler tests + command smoke + `pip check` + `check` + `makemigrations --check` |
| G2 API/schema docs | No change unless proof fails; else minimal upgrade; drf-spectacular only by separate approved plan | G1 stable; schema smoke | schema endpoints + API tests + auth/permission checks |
| G3 Admin import/export | verify django-import-export under Django 6.1 during 4C.3 | after G2 | import/export tests |
| G4 Cache/storage | verify django-redis/storages | after baseline | cache/storage smoke |
| G5 Auth/security | only security-motivated minimal bumps | CVE evidence | auth/JWT/axes tests |
| G6 Docs/scientific/compiled | only if needed | wheel evidence | import/PDF/NLP smoke |
| G7 Transitive/security | only if needed | `pip check`/advisory | full suite |

No group starts before Docker recovery and live baseline evidence.

## 7. Environment baseline validation

**BLOCKED** (Docker unavailable). Required after recovery: Python 3.14.11; Django 5.2.x; PG16; Redis7; `pip check`; `manage.py check`; `makemigrations --check --dry-run`; targeted scheduler/API schema baseline.

## 8. Verdict

**BLOCKED.** Docker Desktop Linux engine not running; existing stack/volumes not verified this session (but no destructive action taken). No dependency changes made. Phase 4C.2.2 may begin only after Docker engine is restored and live baseline validation passes.
