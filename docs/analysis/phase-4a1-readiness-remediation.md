# Phase 4A.1 — Readiness Remediation and Architecture Decision Validation

**Status:** Analysis/planning report only. No implementation.  
**Date:** 2026-12-15.  
**Repository:** `/mnt/d/docker/hris-management`.  
**Branch/HEAD:** `main` @ `f1107e498d6fd7483e31a877fd0faf85ce543df9` (`f1107e49`), in sync with `origin/main` (0 ahead, 0 behind).  
**Predecessor:** `docs/analysis/phase-4a-standalone-modernization-audit.md` — concluded **NOT READY FOR PHASE 4B** with eight blockers.  
**Final gate:** **NOT READY FOR PHASE 4B** (see Section K).

> This report validates decisions and designs safe sequences. It does **not** upgrade Django/Python/PostgreSQL, change dependencies, rename code/app labels, edit migrations, change Docker/CI, modify mobile code, create/destroy databases, stage, commit, push, or touch production data. Every pre-existing user change is preserved. The full backend suite is being executed against a disposable test database for baseline evidence; no test is hidden, skipped, removed, or softened.

---

## A. Git baseline, scope, and preservation

| Check | Evidence | Finding | Status | Severity |
|---|---|---|---|---|
| Repository path | `/mnt/d/docker/hris-management` | WSL path for `D:\docker\hris-management` | PASS | LOW |
| Branch | `git branch --show-current` → `main` | Expected branch | PASS | LOW |
| HEAD | `f1107e498d6fd7483e31a877fd0faf85ce543df9` (`fix(movement): enforce same-day and lifecycle eligibility rules`) | Expected Phase 3E commit; not amended or advanced | PASS | LOW |
| `origin/main` | Same SHA; `git rev-list --left-right --count origin/main...HEAD` → `0 0` | No ahead/behind divergence | PASS | LOW |
| Staged changes | `git diff --cached --name-only` empty | No staging performed | PASS | LOW |
| Pre-existing modified files (4) | `docs/analysis/backend-ci-fix.md`, `docs/testing/test-results.md`, `mobile/horilla_mobile/.gitignore`, `mobile/horilla_mobile/pubspec.lock` | Preserved byte-for-byte; not staged | NOTED | MEDIUM |
| Pre-existing untracked files (6) | `docs/analysis/backend-ci-residual-failures.md`, `docs/analysis/backend-ci-residual-remediation.md`, `docs/analysis/phase-2-final-verification.md`, `docs/analysis/phase-3a-organization-design.md`, `docs/analysis/rebranding-audit.md`, `mobile/horilla_mobile/devtools_options.yaml` | Preserved | NOTED | MEDIUM |
| Phase 4A audit report | `docs/analysis/phase-4a-standalone-modernization-audit.md` | Retained; not deleted or rewritten | PASS | MEDIUM |
| Destructive git operations | None performed: no reset, clean, restore, stash, rebase, amend, squash, force-push, stage, commit, or push | Safety constraint met | PASS | CRITICAL |
| Product/config changes | None performed in Phase 4A.1 | Only this report is added | PASS | CRITICAL |

**Dirty-worktree finding:** PARTIAL. The repository has 10 pre-existing unrelated changes plus the Phase 4A audit report. This is not a clean implementation baseline, but it is stable and understood. Phase 4B must use explicitly scoped commits and must not stage unrelated files. If a clean worktree is mandatory, the user must decide how to isolate the existing work; this report does not move or stash it.

---

## B. Full backend test baseline and reconciliation

### B.1 Discovery evidence

Discovery was executed inside the `web` container using Django's `DiscoverRunner` on 2026-12-15.

| Measurement | Exact count | Meaning | Status |
|---|---:|---|---|
| Installed apps | 57 | Full `INSTALLED_APPS` list in Section B.2 | PASS |
| Installed-app-label discovery | 3034 | Tests found when querying each installed app label; includes third-party app tests (`mathfilters` 66, Django contrib 5, `token_blacklist` 1) | PASS |
| Default project discovery | **3057** | Tests found by `python manage.py test` with no labels; authoritative for the full sequential run | PASS |
| Difference | 23 | The two methods are not identical: label discovery includes installed third-party tests; default project discovery includes `horilla.tests` (94) and `dynamic_fields.tests` (1) but not the third-party app tests. The net difference is 23. Both counts are preserved; 3057 is the full-run count. | PARTIAL |

Key installed-app-label counts:

| App label | Tests | Evidence |
|---|---:|---|
| `hris_movement` | 62 | Phase 3E module; preserved |
| `hris_employee` | 46 | Phase 3E module; preserved |
| `hris_organization` | 165 | Phase 3E module; preserved |
| `employee` | 37 | Legacy employee module; preserved |
| `horilla_api` | 152 | Current discovery; explained below |
| `hris_branding` | 19 | Branding baseline preserved |

**`horilla_api` 150 vs 152 reconciliation:** `docs/testing/test-results.md` B-01 recorded 150 `horilla_api` tests on 2026-11-30. Commit `659c6da4` (2026-12-01, “API schema visibility boundary”) added two tests to `backend/horilla_api/tests/test_api_versioning.py`, making the current count 152. The current module counts are:

| Module | Tests |
|---|---:|
| `test_api_login_lockout` | 4 |
| `test_api_versioning` | 4 |
| `test_api_without_session` | 4 |
| `test_api_write_target_scoping` | 11 |
| `test_attendance_mail_authz` | 6 |
| `test_capabilities` | 7 |
| `test_directory_access` | 5 |
| `test_document_api_authz` | 5 |
| `test_employee_self_edit` | 8 |
| `test_geofence_bypass_vector` | 3 |
| `test_geofence_enforcement` | 5 |
| `test_health_version` | 2 |
| `test_jwt_auth` | 7 |
| `test_leave_allocation_approval` | 8 |
| `test_leave_request_write_scoping` | 10 |
| `test_linkedin_account_scoping` | 3 |
| `test_manager_permission_403` | 2 |
| `test_manager_target_scoping` | 5 |
| `test_mobile_home` | 11 |
| `test_onboarding_portal_token` | 2 |
| `test_pagination_page_size` | 3 |
| `test_project_task_detail_scoping` | 4 |
| `test_reimbursement_approval` | 7 |
| `test_tenant_scoping` | 6 |
| `test_throttling` | 4 |
| `test_token_refresh` | 7 |
| `test_token_revocation` | 3 |
| `test_write_permissions` | 6 |
| **Total** | **152** |

### B.2 Installed apps (57)

| # | App label | Import path |
|---:|---|---|
| 1 | `admin` | `django.contrib.admin` |
| 2 | `auth` | `django.contrib.auth` |
| 3 | `contenttypes` | `django.contrib.contenttypes` |
| 4 | `sessions` | `django.contrib.sessions` |
| 5 | `messages` | `django.contrib.messages` |
| 6 | `staticfiles` | `django.contrib.staticfiles` |
| 7 | `sites` | `django.contrib.sites` |
| 8 | `notifications` | `notifications` |
| 9 | `mathfilters` | `mathfilters` |
| 10 | `corsheaders` | `corsheaders` |
| 11 | `simple_history` | `simple_history` |
| 12 | `django_filters` | `django_filters` |
| 13 | `widget_tweaks` | `widget_tweaks` |
| 14 | `auditlog` | `auditlog` |
| 15 | `django_apscheduler` | `django_apscheduler` |
| 16 | `axes` | `axes` |
| 17 | `rest_framework` | `rest_framework` |
| 18 | `rest_framework_simplejwt` | `rest_framework_simplejwt` |
| 19 | `token_blacklist` | `rest_framework_simplejwt.token_blacklist` |
| 20 | `drf_yasg` | `drf_yasg` |
| 21 | `horilla_auth` | `horilla_auth` |
| 22 | `horilla_theme` | `horilla_theme` |
| 23 | `base` | `base` |
| 24 | `employee` | `employee` |
| 25 | `recruitment` | `recruitment` |
| 26 | `leave` | `leave` |
| 27 | `pms` | `pms` |
| 28 | `onboarding` | `onboarding` |
| 29 | `asset` | `asset` |
| 30 | `attendance` | `attendance` |
| 31 | `payroll` | `payroll` |
| 32 | `accessibility` | `accessibility` |
| 33 | `horilla_audit` | `horilla_audit` |
| 34 | `horilla_widgets` | `horilla_widgets` |
| 35 | `horilla_crumbs` | `horilla_crumbs` |
| 36 | `horilla_documents` | `horilla_documents` |
| 37 | `horilla_views` | `horilla_views` |
| 38 | `horilla_automations` | `horilla_automations` |
| 39 | `horilla_api` | `horilla_api` |
| 40 | `biometric` | `biometric` |
| 41 | `helpdesk` | `helpdesk` |
| 42 | `offboarding` | `offboarding` |
| 43 | `horilla_backup` | `horilla_backup` |
| 44 | `project` | `project` |
| 45 | `horilla_meet` | `horilla_meet` |
| 46 | `report` | `report` |
| 47 | `whatsapp` | `whatsapp` |
| 48 | `horilla_ldap` | `horilla_ldap` |
| 49 | `horilla_dbtemplate` | `horilla_dbtemplate` |
| 50 | `horilla_tour` | `horilla_tour` |
| 51 | `master_import` | `master_import` |
| 52 | `hris_branding` | `hris_branding` |
| 53 | `hris_organization` | `hris_organization` |
| 54 | `hris_employee` | `hris_employee` |
| 55 | `hris_movement` | `hris_movement` |
| 56 | `geofencing` | `geofencing` |
| 57 | `facedetection` | `facedetection` |

### B.3 Test modules by installed app label

The full module-level table is retained at `/tmp/opencode/phase4a1/test_modules.md`. Largest surfaces: `payroll` 1192, `base` 334, `attendance` 314, `hris_organization` 165, `horilla_api` 152, `leave` 133, `master_import` 110, `recruitment` 98, `report` 93, `hris_movement` 62. No module was disabled, skipped, or removed to improve the result.

Default project discovery additionally includes:

| Top-level module group | Tests |
|---|---:|
| `horilla.tests.*` (settings environment, XSS, export/search scope, version exposure, startup diagnostics, translations) | 94 |
| `dynamic_fields.tests` | 1 |

### B.4 Full sequential isolated run

| Item | Evidence |
|---|---|
| Command | `docker-compose exec -T web python manage.py test --verbosity=2 --noinput` |
| Authoritative log | `/tmp/opencode/phase4a1_full_backend_suite_final.log` (start `2026-12-16T17:42:30+07:00`, end `2026-12-16T18:21:57+07:00`, exit `1`) |
| Diagnostic log | `/tmp/opencode/phase4a1/locale_diagnostic.log` — the 12 failing/error cases rerun with `LANGUAGE_CODE=en-us` |
| Runner mode | Sequential, isolated; Django created and destroyed disposable `test_hris_management` |
| Test database configuration | `DATABASE_URL` points to local Compose service `db` / database `hris_management`; Django test alias used `test_hris_management` on the same PostgreSQL `16.16` container. No other database was used. |
| Live/production DB | Not used; no production data read or modified |
| Container environment | `DEBUG=1`, `HORILLA_ENV=development`, `LANGUAGE_CODE=id`, `TIME_ZONE=Asia/Jakarta`, `ALLOWED_HOSTS=localhost,127.0.0.1`, `HORILLA_SKIP_RELEASE_TASKS=0`; `DATABASE_URL`/`REDIS_URL` set to local Compose services (values not recorded here); `DJANGO_SETTINGS_MODULE` unset in the shell, with `manage.py` supplying `horilla.settings`. |
| CI-equivalent difference | Prior evidence used `DEBUG=0`, `HORILLA_ENV=test`, `LANGUAGE_CODE=en-us`, `TIME_ZONE=Asia/Kolkata`; locale differences must be classified, not hidden |
| Prior attempts | Attempt 1 timed out with exit `143`; attempt 2 exited `2` because a stale disposable `test_hris_management` remained occupied; attempt 3 was interrupted by a 1800-second harness timeout (exit `143`) after 717 completed tests and left an orphaned process; attempt 4 used direct capture but ended with exit `137` (SIGKILL, no final summary); attempt 5 is authoritative and completed normally with a final summary and exit `1`. Only disposable test databases/processes were touched; no live DB data was changed. |

**Full-run result:** COMPLETE but **NOT GREEN**. The authoritative run discovered and executed **3057** tests in **2048.749s**. Django reported `FAILED (failures=11, errors=1, expected failures=1)`; therefore **3044 passed**, **11 failed**, **1 errored**, **0 skipped**, and **1 expected failure**. Final exit code was **1**. The runner completed normally: it printed its final summary and destroyed `test_hris_management`. This is a complete suite, not a partial execution. A focused diagnostic of all 12 failing/error cases under `LANGUAGE_CODE=en-us` passed 11/12; the sole remaining failure is the local `staticfiles`/favicon artifact. Full per-case classification is in `docs/analysis/phase-4a2-final-readiness-and-architecture-decisions.md`.

**Warnings observed during discovery/startup (not suppressed):**

| Warning | Location | Classification | Severity |
|---|---|---|---|
| `RuntimeWarning: Accessing the database during app initialization is discouraged` | `django/db/backends/utils.py:98`, triggered during app initialization | Pre-existing upstream/application startup behavior; recorded risk, not a test failure by itself | MEDIUM |
| `SyntaxWarning: invalid escape sequence '\w'` | `/app/payroll/tests/test_tax_forms.py:382` | Pre-existing test-source warning; does not invalidate the test but should be fixed in a separate authorized change | LOW |
| Django request `WARNING ... Forbidden` / `Unauthorized` lines | Expected negative authorization tests | Expected behavior under verbosity 2 | LOW |

### B.5 Baseline defect vs environment classification

Prior evidence in `docs/testing/test-results.md` and `docs/analysis/backend-ci-residual-*.md` establishes these categories:

| Category | Examples | Classification | Handling |
|---|---|---|---|
| Local-only artifact | `staticfiles` favicon scan failing because `collectstatic` copies Ionicons dev-server HTML into the named volume; clean checkout passes | Environment artifact, not source defect | Do not weaken the test; use clean checkout or exclude copied volume in CI-equivalent runs |
| Local configuration / locale expectation | 11 cases originally failed under `LANGUAGE_CODE=id` because English-only test expectations assumed `en-us` | Environment/config for 10; 1 real locale defect (`strftime("%A")` vs translated weekday) was fixed in `876c56c8` | Compare failures under `en-us`; do not hide `id` behavior |
| Intentional security boundary vs test assumption | Swagger schema 401 under `DEBUG=0`; schema is admin-only by design | Baseline test defect, not a production security defect | Fixed by `659c6da4` tests; do not relax permissions |
| Genuine source defect | Missing `|escapejs` in two branding templates | Fixed in `e7891ac4` | Preserved fix; no rollback |
| Historical full-suite state | `2778` discovered / `2763` pass / 13 fail / 1 error / 1 expected failure (CI-04); `2784` run / `2782` pass / 1 local-only fail / 1 expected failure (REM-06) | Historical baselines, not current 3057-test result | Report chronology; do not conflate counts |

**Gate:** Evidence-complete = **PASS**; green baseline = **FAIL**. The suite completed normally but is not green (exit 1; 11 failures, 1 error, 1 expected failure). The 11 locale-driven cases and 1 local artifact are classified in Phase 4A.2; no test was hidden, skipped, removed, or weakened.

---

## C. Current stack and every declared dependency

### C.1 Current stack facts (correcting stale Phase 4A figures)

| Item | Phase 4A audit said | Verified Phase 4A.1 fact | Evidence | Status |
|---|---|---|---|---|
| Django declared | `==5.2.9` | `Django~=5.2.17` | `backend/requirements.txt:28` | PARTIAL (audit stale) |
| Django installed | `5.2.9` | `5.2.19` | container `pip` / discovery environment | PASS |
| `pyproject.toml` | `requires-python = ">=3.10,<3.15"` | No `requires-python`; Ruff-only config with `target-version = "py312"` | `backend/pyproject.toml:1,14-16` | FAIL (audit stale) |
| Python runtime | 3.12 | 3.12 (`python:3.12-slim`, CI `python-version: "3.12"`) | `backend/Dockerfile:2`, `.github/workflows/backend.yml:37-40` | PASS |
| PostgreSQL | 16-alpine | 16-alpine; live dev server `16.16` | Compose files, read-only `psql` | PASS |
| Redis | 7-alpine | 7-alpine | Compose files | PASS |
| Mobile | `horilla_mobile 2.0.0+17`, Dart `^3.9.0` | Confirmed | `mobile/horilla_mobile/pubspec.yaml:1,11,14` | PASS |
| App version | `2.4.0`, `API_VERSION=1` | Confirmed | `backend/horilla/__version__.py:8,16` | PASS |

### C.2 `backend/requirements.txt` — every declared dependency

Method: every non-comment line in `backend/requirements.txt` was inspected; installed versions were read from the container; latest versions and `Requires-Python`/framework classifiers were fetched from the official PyPI JSON API on 2026-12-15. Classifiers are declared support, not hard runtime exclusions; “evidence gap” means runtime validation is required before relying on the package at the target stack. No package was upgraded, removed, or replaced.

| Package | Declared | Installed | Latest (2026-12-15) | Target-stack finding | Status | Severity |
|---|---|---|---|---|---|---|
| `Django` | `~=5.2.17` | 5.2.19 | 6.1.4 | Declared 5.2.x; PyPI 6.1.4 requires >=3.12 and officially supports Python 3.14/3.15. Upgrade itself is staged/unverified. | PARTIAL | HIGH |
| `django-environ` | `==0.14.0` | 0.14.0 | 0.14.0 | Latest has Django 6.0 + Python 3.14 classifiers but no 6.1 classifier; evidence gap, not a hard metadata exclusion. | PARTIAL | MEDIUM |
| `psycopg2-binary` | `>=2.9.13,<3` | 2.9.13 | 2.9.13 | Python 3.14 wheels present; supports 3.14/3.15. Keep range; PostgreSQL 19 driver behavior still needs rehearsal. | PARTIAL | HIGH |
| `django-apscheduler` | `==0.7.0` | 0.7.0 | 0.7.0 | Latest 0.7.0 is Beta, Django <=5.1 and Python <=3.12 classifiers. Declared support blocks target; no newer release found. | FAIL | CRITICAL |
| `django-auditlog` | `==3.4.1` | 3.4.1 | 3.4.3 | Installed 3.4.1 stops at Django 5.2/Python 3.13; latest 3.4.3 declares Django 6.1 and Python 3.14. Upgrade requires approval. | PARTIAL | HIGH |
| `django-cors-headers` | `==4.9.0` | 4.9.0 | 4.9.0 | Latest declares Django <=6.0 and Python 3.14; no 6.1 classifier. Evidence gap requiring runtime validation. | PARTIAL | MEDIUM |
| `django-filter` | `==26.1` | 26.1 | 26.2 | Installed 26.1 declares Django 6.1 and Python 3.14. | PASS | LOW |
| `django-import-export` | `==4.4.1` | 4.4.1 | 4.4.7 | Latest 4.4.7 declares Django <=5.2 and Python <=3.13. Declared support blocks Django 6.1/Python 3.14. | FAIL | HIGH |
| `django-mathfilters` | `==1.0.0` | 1.0.0 | 1.0.0 | Very old classifiers; pure-Python py3-none-any wheel. No hard Python exclusion, but target runtime must be validated. | NOT VERIFIED | MEDIUM |
| `django-model-utils` | `==5.0.0` | 5.0.0 | 5.0.0 | Latest declares Django <=5.1 and Python <=3.12. Declared support blocks target. | FAIL | HIGH |
| `django-redis` | `==5.4.0` | 5.4.0 | 7.0.0 | Installed 5.4.0 declares Django <=4.2/Python <=3.11; latest 7.0.0 declares Django <=6.0/Python 3.14. Upgrade needed and still no 6.1 classifier. | FAIL | HIGH |
| `django-simple-history` | `==3.13.0` | 3.13.0 | 3.13.0 | Latest declares Django <=6.0 and Python 3.14; no 6.1 classifier. History/migration-sensitive; validate before any move. | PARTIAL | HIGH |
| `django-storages` | `==1.14.6` | 1.14.6 | 1.14.6 | Latest declares Django <=5.1 and Python <=3.12. Declared support blocks target. | FAIL | HIGH |
| `django-widget-tweaks` | `==1.5.1` | 1.5.1 | 1.6.0 | Installed 1.5.1 stops at Django 5.2/Python 3.13; latest 1.6.0 declares Django 6.1/Python 3.14. Upgrade requires approval. | PARTIAL | HIGH |
| `djangorestframework` | `==3.18.3` | 3.18.3 | 3.18.3 | Declares Django 5.2/6.0/6.1 and Python 3.10-3.15. | PASS | LOW |
| `djangorestframework-simplejwt` | `==5.5.1` | 5.5.1 | 5.5.1 | Latest declares Django <=5.2 and Python <=3.13. Declared support blocks Python 3.14/Django 6.1 despite DRF alignment. | FAIL | HIGH |
| `PyJWT` | `==2.15.1` | 2.15.1 | 2.15.1 | Declares Python 3.14/3.15. | PASS | LOW |
| `drf-yasg` | `==1.21.15` | 1.21.15 | 1.21.18 | Latest 1.21.18 declares Django <=5.2 and Python <=3.13. Declared support blocks target; schema tests must be redesigned if replaced. | FAIL | CRITICAL |
| `numpy` | `>=1.26,<3` | 2.5.5 | 2.5.5 | Python 3.14 wheels present; declares Python 3.14/3.15. | PASS | LOW |
| `openpyxl` | `==3.1.5` | 3.1.5 | 3.1.5 | Pure Python; requires_python >=3.8 despite stale classifiers. Runtime import under 3.14 still needs validation. | PARTIAL | MEDIUM |
| `pandas` | `>=2.1,<4` | 3.1.1 | 3.1.2 | Python 3.14 wheels present; declares Python 3.14/3.15. | PASS | LOW |
| `XlsxWriter` | `==3.2.9` | 3.2.9 | 3.3.6 | Pure Python; latest adds Python 3.14 classifier. Current wheel is py3-none-any. | PARTIAL | LOW |
| `pdfkit` | `==1.0.0` | 1.0.0 | 1.0.0 | Pure Python; classifiers stale. Runtime behavior under 3.14 needs validation. | NOT VERIFIED | MEDIUM |
| `PyMuPDF` | `>=1.28.2,<2` | 1.28.2 | 2.2 | Installed 1.28.2 has cp314 manylinux wheel. Keep deliberate major cap <2 absent approval. | PASS | LOW |
| `reportlab` | `==4.0.9` | 4.0.9 | 5.1.3 | Pure Python py3-none-any wheel; latest supports 3.14/3.15. | PASS | LOW |
| `xhtml2pdf` | `==0.2.17` | 0.2.17 | 0.2.29 | Pure Python py3-none-any wheel; current supports Python >=3.8. | PASS | LOW |
| `beautifulsoup4` | `==4.15.0` | 4.15.0 | 4.15.0 | Pure Python; requires_python >=3.7. | PASS | LOW |
| `requests` | `==2.34.2` | 2.34.2 | 2.34.2 | Declares Python 3.14/3.15. | PASS | LOW |
| `requests-oauthlib` | `==2.0.0` | 2.0.0 | 2.0.0 | Pure Python; stale classifiers but no hard exclusion. Validate import under 3.14. | NOT VERIFIED | LOW |
| `urllib3` | `>=2.8.0,<3` | 2.8.0 | 2.8.1 | Declares Python 3.14/3.15. | PASS | LOW |
| `google-api-python-client` | `==2.200.0` | 2.200.0 | 2.204.1 | Installed declares Python 3.14; latest adds 3.15. | PASS | LOW |
| `google-auth-oauthlib` | `==1.4.1` | 1.4.1 | 1.5.0 | Installed declares Python 3.14; latest adds 3.15. | PASS | LOW |
| `google-cloud-storage` | `==3.0.0` | 3.0.0 | 3.18.1 | Installed classifiers stop at 3.12; pure Python and latest declares 3.14/3.15. Validate current version or approve upgrade. | PARTIAL | MEDIUM |
| `geopy` | `==2.5.0` | 2.5.0 | 2.5.0 | Declares Python 3.14/3.15. | PASS | LOW |
| `pyzk` | `==0.9` | 0.9 | 0.9 | Sdist-only pure Python with no metadata/classifiers. Import and biometric integration must be validated under 3.14. | NOT VERIFIED | MEDIUM |
| `pillow` | `>=13.0.0,<14` | 13.0.0 | 13.0.0 | Python 3.14 wheels present; declares Python 3.14/3.15. | PASS | LOW |
| `cryptography` | `>=50.0.0,<51` | 50.0.2 | 51.0.1 | Python 3.14 wheels present; declares Python 3.14/3.15. | PASS | LOW |
| `django-axes` | `==8.3.1` | 8.3.1 | 9.1.0 | Installed 8.3.1 declares Python 3.14 but Django <=6.0; latest 9.1.0 declares Django 6.1/Python 3.14. Upgrade requires approval. | PARTIAL | HIGH |
| `sentry-sdk` | `==2.69.1` | 2.69.1 | 3.1.0 | Declares Python 3.14/3.15. | PASS | LOW |
| `swapper` | `==1.5.0` | 1.5.0 | 1.5.0 | Latest declares Django <=5.2 and Python <=3.13. Declared support blocks target; auth model substitution is migration-sensitive. | FAIL | HIGH |
| `whitenoise` | `==6.9.0` | 6.9.0 | 6.12.0 | Latest declares Django <=6.0 and Python 3.14; no 6.1 classifier. Validate static serving under target. | PARTIAL | MEDIUM |
| `APScheduler` | `==3.11.3` | 3.11.3 | 3.11.3 | Declares Python 3.14; Django integration depends on django-apscheduler blocker. | PARTIAL | HIGH |
| `python-dateutil` | `==2.9.0.post0` | 2.9.0.post0 | 4.0.0 | Pure Python; current classifiers stop at 3.12, latest major 4.0.0 supports 3.14/3.15. Validate current pin or approve major upgrade. | PARTIAL | MEDIUM |
| `pytz` | `==2026.3.post1` | 2026.3.post1 | 2026.6 | Pure Python; current classifiers stop at 3.13, latest adds 3.14. Validate current pin. | PARTIAL | LOW |
| `arabic-reshaper` | `==3.0.1` | 3.0.1 | 3.1.0 | Installed declares Python 3.14; latest adds 3.15. | PASS | LOW |
| `click` | `==8.5.0` | 8.5.0 | 8.5.1 | Requires Python >=3.10; no classifier evidence but pure Python. | PARTIAL | LOW |
| `phonenumbers` | `==9.0.39` | 9.0.39 | 9.0.45 | Pure Python; classifiers stop at 3.12 with no hard exclusion. Validate under 3.14. | NOT VERIFIED | LOW |
| `pycountry` | `==24.6.1` | 24.6.1 | 26.2.16 | Current classifiers stop at 3.12; latest declares 3.14. Validate current pin or approve upgrade. | PARTIAL | LOW |
| `python-bidi` | `>=0.6.11,<0.7` | 0.6.12 | 0.6.12 | Declares Python 3.14. | PASS | LOW |
| `rapidfuzz` | `>=3.14.6,<4` | 3.14.6 | 3.14.7 | Python 3.14 wheels present; declares Python 3.14. | PASS | LOW |
| `spacy` | `>=3.8.16,<3.9` | 3.8.18 | 3.8.21 | Installed 3.8.18 declares Python >=3.10,<3.16 with cp314 wheels; project header <3.15 is stale. Project <3.9 cap/model pin remains a policy decision. | PARTIAL | HIGH |
| `preshed` | `==3.0.13` | 3.0.13 | 3.0.16 | Installed 3.0.13 declares Python <3.15 with cp314 wheels; pinned for spaCy issue 14058. Do not lift without model/runtime validation. | PARTIAL | HIGH |
| `en_core_web_sm` | GitHub release wheel `3.8.0` | 3.8.0 | not on PyPI | GitHub release wheel is `py3-none-any`; must stay aligned with spaCy 3.8.x. | PARTIAL | HIGH |
| `bleach` | `==6.4.0` | 6.4.0 | 6.4.0 | Declares Python 3.14; classifier status Inactive. No target exclusion, but maintenance risk. | PASS | MEDIUM |
| `tinycss2` | `==1.5.1` | 1.5.1 | 1.5.1 | Declares Python 3.14. | PASS | LOW |
| `gunicorn` | `==23.0.0` | 23.0.0 | 27.0.1 | Installed classifiers stop at Python 3.12; latest 27.0.1 stops at 3.13 though requires_python >=3.10. Pure Python; validate under 3.14. | PARTIAL | MEDIUM |
| `packaging` | `==26.3` | 26.3 | 26.4 | Declares Python 3.14/3.15. | PASS | LOW |
| `msgpack` | `>=1.2.2,<2` | 1.2.4 | 1.2.4 | Python 3.14 wheels present; requires Python >=3.10. | PASS | LOW |
| `setuptools` | `==84.1.0` | 84.1.0 | 84.2.1 | Requires Python >=3.10; pure Python. | PARTIAL | LOW |
| `coverage` | `>=7.0` | 7.18.0 | 7.18.0 | Declares Python 3.14/3.15/3.16. | PASS | LOW |
| `tblib` | `==3.2.2` | 3.2.2 | 3.2.2 | Declares Python 3.14. | PASS | LOW |

`django-axes[ipware]`, `sentry-sdk[django]`, and `en_core_web_sm @ <URL>` extras/direct URL forms are included above. `backend/pyproject.toml` contains Ruff configuration only; it declares no runtime dependencies and no `requires-python`.

### C.3 Dependency-gate conclusion

**FAIL / NOT READY.** The target stack is not currently supportable by declared package metadata. The most serious blockers are `django-apscheduler`, `drf-yasg`, `djangorestframework-simplejwt`, `django-import-export`, `django-model-utils`, `django-storages`, `swapper`, and `django-redis`. Several have newer versions that declare wider support, but no upgrade is authorized by this report.

---

## D. Proposed target stack validation

### D.1 Official source findings

| Target | Official evidence | Finding | Status | Severity |
|---|---|---|---|---|
| Django `6.1.4` | `https://www.djangoproject.com/download/` says latest official version is `6.1.4`; release table shows mainstream support to April 2027, extended to December 2027 | Valid target release, supported | PASS | MEDIUM |
| Django 6.1 Python support | `https://docs.djangoproject.com/en/6.1/releases/6.1/` says Django 6.1 supports Python 3.12, 3.13, 3.14, and 3.15 as of 6.1.3 | Python `3.14.x` is officially supported by Django 6.1 | PASS | MEDIUM |
| Django 5.2 LTS | Download page shows `5.2.20`, LTS to April 2028 | Safer intermediate baseline than jumping directly to 6.1 | PASS | MEDIUM |
| DRF | `https://www.django-rest-framework.org/` requires Django `5.2, 6.0, 6.1` and Python `3.10–3.15` | REST layer supports the proposed Django/Python pair | PASS | LOW |
| Python `3.14.11` | `https://www.python.org/downloads/` lists `3.14.11` (2026-12-08) as latest 3.14 patch | Valid target patch at report date; pin exact patch during implementation | PASS | MEDIUM |
| Python `3.15.3` | Same Python page; latest stable overall | Django 6.1 and DRF support it, but the project’s own policy/cap and model coupling still require a decision | PARTIAL | HIGH |
| PostgreSQL `19.0` | `https://www.postgresql.org/support/versioning/` shows current minor `19.0`, supported, first release 2026-11-19, final release 2031-11-19 | Valid supported major, but very new; rehearsal required | PASS (target selection) | HIGH |
| PostgreSQL `16.16` | Same page; supported to 2028-11-09 | Current base is still supported; no emergency forcing PG19 | PASS | LOW |

### D.2 Django `6.1.4` feasibility

| Aspect | Finding | Status |
|---|---|---|
| Framework release/support | Official and supported | PASS |
| Python pairing | Officially supports 3.14 | PASS |
| Application compatibility | Not executed; no target-stack test run | NOT VERIFIED |
| Dependency declarations | Multiple core packages stop at Django 5.2/6.0 or are Beta with older classifiers | FAIL |
| Migration compatibility | 338 applied migrations, 1115 FKs; no migration rewrites allowed | PARTIAL (risk understood) |

**Conclusion:** Django `6.1.4` is a valid future target, but **not an approved or executable target now**. A safer sequence is Django `5.2.19/5.2.20` → `6.0.x` → `6.1.4`, with dependency decisions and regression gates between steps.

### D.3 Python `3.14.x` feasibility

| Aspect | Finding | Status |
|---|---|---|
| Django/DRF support | Supported | PASS |
| Compiled wheels for current pins | Verified on PyPI for `psycopg2-binary 2.9.13`, `numpy 2.5.5`, `pandas 3.1.1`, `PyMuPDF 1.28.2`, `pillow 13.0.0`, `cryptography 50.0.2`, `rapidfuzz 3.14.6`, `spacy 3.8.18`, `preshed 3.0.13`, `msgpack 1.2.4` | PASS (Linux/manylinux evidence; cross-platform NOT VERIFIED) |
| spaCy claim correction | `spacy 3.8.18` metadata is `Requires-Python <3.16,>=3.10`, not `<3.15`. The Phase 4A statement that 3.15 is permanently impossible because of spaCy itself is stale. | PARTIAL |
| Project policy | `requirements.txt` header still says 3.15 cannot start the app; project pins spaCy `<3.9`, `preshed==3.0.13`, and `en_core_web_sm 3.8.0` | FAIL for 3.15; PARTIAL for 3.14 |
| Import-time risk | `backend/recruitment/views/views.py:28` imports `spacy`; `:3920` loads `en_core_web_sm` at import time; consumers at `:4146` and `:4168` | HIGH; must be exercised under 3.14 |
| `pyproject.toml` | No `requires-python`; only Ruff `target-version = "py312"` | PARTIAL |

**Conclusion:** Python `3.14.x` is the correct conservative candidate, but not validated. Python `3.15.x` is no longer blocked by spaCy package metadata alone; it is blocked by the project’s declared policy and spaCy/model/preshed version coupling. No policy change is made here.

### D.4 Recommended target policy (proposal only)

1. Keep current runtime **Python 3.12 / Django 5.2 / PostgreSQL 16** as the stable baseline.
2. For the modernization phase, target **Python 3.14.11 / Django 6.1.4 / PostgreSQL 19.0** only after dependency remediation and rehearsal.
3. Do not target Python 3.15 until the spaCy/model/Py project policy is explicitly revisited and approved.
4. Do not treat package classifiers as proof of runtime compatibility; run the full suite in a disposable target-stack environment.

---

## E. Internal Horilla namespace preservation and external/internal identity split

### E.1 External vs internal identity

| Layer | External identity (safe to transition) | Internal namespace (preserve for v1.0.0) |
|---|---|---|
| Product display name | HRIS Management in UI, docs, marketing, About page | Historical attribution remains Horilla where legally required |
| Version source | New HRIS product version/capability source may be introduced | `horilla.__version__` remains a compatibility re-export until explicitly retired |
| Health/capabilities | Additive HRIS identity fields may be introduced | Existing `product:"horilla"` and `api:1` must not change in this phase |
| Environment names | `HRIS_*` may be preferred with `HORILLA_*` fallback | Existing `HORILLA_*` must remain readable during rollout |
| Python package/settings | A new `hris_management` facade may delegate | `backend/horilla`, `horilla.settings`, `horilla.urls`, `horilla.wsgi` remain canonical during this phase |
| Django apps | User-facing labels may be presented as HRIS modules | `horilla_*` app labels, model names, table names, content types, permissions remain unchanged |
| Auth model | Human-facing wording may say HRIS user | `AUTH_USER_MODEL = "horilla_auth.HorillaUser"` remains unchanged |
| Migrations | New first-party migrations only | All existing migrations and app labels remain byte-stable |

### E.2 Why internal renames are high-risk

| Coupling | Evidence | Risk | Status | Severity |
|---|---|---|---|---|
| Settings module | `manage.py:9` sets `horilla.settings`; `base.py:240` `ROOT_URLCONF="horilla.urls"`; `:376` `WSGI_APPLICATION="horilla.wsgi.application"` | Boot failure if renamed without shims | FAIL (coupled) | CRITICAL |
| Installed apps | `base.py:82-112` includes 15 `horilla_*` apps | App labels are migration/content-type identities | FAIL (coupled) | CRITICAL |
| Auth user model | `base.py:323` `AUTH_USER_MODEL="horilla_auth.HorillaUser"` | Changing it affects 1115 FKs and `swappable_dependency` references | FAIL (coupled) | CRITICAL |
| Migration dependencies | Many `migrations.swappable_dependency(settings.AUTH_USER_MODEL)` and `to=settings.AUTH_USER_MODEL` references | Rewriting breaks upgrade path from deployed databases | FAIL (coupled) | CRITICAL |
| Content types/permissions | Django derives `django_content_type` and `auth_permission` codenames from app labels/model names | Renaming can orphan stored permissions and user/group assignments | FAIL (coupled) | CRITICAL |
| Management commands | `createhorillauser`, `horilladumpdata`, `migrateusers`, LDAP commands | Operational scripts and docs depend on command names | PARTIAL | MEDIUM |
| Cache/config | `base.py:292` cache `KEY_PREFIX="horilla"` | Cache invalidation issues if changed without rollout plan | PARTIAL | MEDIUM |
| Templates/static | `horillafilters`, `generic/horilla_form.html`, `horilla_theme` asset paths | Broken template/static lookup if mass-renamed | PARTIAL | HIGH |

### E.3 Recommended preservation strategy

1. **Do not rename** the `horilla` project package, `DJANGO_SETTINGS_MODULE`, `horilla_*` app labels, `AUTH_USER_MODEL`, table names, content types, permissions, or applied migration files in Phase 4B.
2. Introduce thin first-party facades (`hris_management` identity/version/settings aliases) that delegate to the preserved internals.
3. Add aliases for environment variables and management commands; keep old names functional.
4. Treat every internal legacy identifier as “technical debt with migration consequence,” not branding.
5. Revisit any rename only as a separate migration project with a backup/restore drill, data migration tests, permission reassignment validation, and explicit approval.

**Finding:** FAIL for current independence, PASS for preservation plan. Severity: CRITICAL for any attempted rename; LOW if the preservation strategy is adopted.

---

## F. Backward-compatible mobile/API product identity transition

### F.1 Current contract

| Side | Evidence | Finding |
|---|---|---|
| Backend | `backend/horilla/urls.py:55-57` returns `{"status":"ok","product":"horilla","api":API_VERSION}` with `API_VERSION=1` | Product is a runtime contract, not just branding |
| Mobile probe | `auth_api.dart:52-82` checks `status == "ok"`, then `product == "horilla"` and integer `api >= 1` before credentials are sent | A backend-only product rename causes “not a Horilla server” before login |
| Mobile parser | `auth_models.dart:17-24` also rejects any product other than `horilla` | Second independent rejection point |
| Mobile identity | `package: horilla_mobile`, description `Horilla HR — ...`, version `2.0.0+17`, Android `com.cybrosys.horilla_project`, iOS `com.cybrosys.horilla`, default host `hr.demo.horilla.com`, keys `horilla.session`, `horilla.profile`, `horilla.biometric_unlock`, `horilla.retryAttempt`, `horilla.skipAuth`, `horilla.retried` | Branding and runtime coupling |
| Deployed inventory | No supported deployed mobile-version inventory found; comments mention a sideloaded v1.0.5 device but no fleet-wide inventory | Cutover timing cannot be decided safely |

### F.2 Required property

Changing the backend `product` value alone is unsafe. Because the mobile client probes before credentials, an incompatible value breaks bootstrap rather than degrading a feature. Any transition must ensure an old client continues to receive a value it accepts until its deployment inventory is known.

### F.3 Staged transition design (not implemented)

| Stage | Backend | Mobile | Contract effect | Gate |
|---|---|---|---|---|
| 1 — additive only | Keep `product:"horilla"`, `api:1`; add optional additive fields such as `product_id:"hris-management"` and `brand:"HRIS Management"` | No change required; extra JSON fields are ignored | Existing values unchanged | Full suite + health/contract tests PASS |
| 2 — opt-in canonical identity | Return new canonical product only when a new client sends an explicit opt-in header/query; legacy default remains `horilla` | New build accepts both legacy and canonical values and sends the opt-in header | Old clients unaffected | New mobile build tested; deployed inventory started |
| 3 — rollout | Keep legacy fallback for old clients; monitor use | Roll out new build to managed devices/users | No forced cutover | Inventory confirms old clients can be served or upgraded |
| 4 — deprecation | Flip default to canonical only after approval; keep legacy override for a defined window | Remove legacy acceptance in a later release | API contract integer remains 1 throughout unless a real semantic break requires a version bump | Explicit user approval |

**Decision requirement:** approve the staged approach and authorize a later mobile change. This report does not change API values or mobile code.

---

## G. PostgreSQL 16 → 19 rehearsal plan (plan only)

### G.1 Inspected architecture

| Item | Evidence | Finding |
|---|---|---|
| Compose project | `name: hris-management` (`docker-compose.yml:1`) | Good external project identity |
| Dev image | `postgres:16-alpine` (`docker-compose.yml:76`) | Current major 16 |
| Prod overlay | Reuses `db` service from base file; secrets via `.env` | No separate prod DB version declared in repo |
| Named volume | `postgres_data:/var/lib/postgresql/data` | State must be snapshotted/cloned, not touched |
| Release tasks | Web runs `migrate` and `collectstatic`; scheduler has `HORILLA_SKIP_RELEASE_TASKS=1` | One migrator; preserve this invariant |
| Redis | `redis:7-alpine` | Independent of PG major upgrade |
| Live dev DB | `hris_management`, PostgreSQL `16.16`, UTF8, `en_US.utf8`, 45 MB | Development data only; no production access |
| Extensions | `plpgsql` only | No custom extension inventory blocker found in dev |
| Schema | `public` owner `pg_database_owner`; DB/table owner `hris_user` with `rolsuper=true` | Roles must be remapped carefully in rehearsal |
| Objects | 454 tables, 446 sequences, 338 `django_migrations` rows across 44 apps, 2109 public indexes | Sizeable Django schema; logical restore must be verified |
| Constraints | 454 primary, 1115 foreign keys, 249 unique, 25 check | Data integrity checks must include FK validation |
| Backup drill | `scripts/backup_restore_drill.sh` uses `pg_dump -Fc`, `pg_restore --no-owner --no-privileges`, scratch DB/volume, row counts and media manifests | Existing procedure is a good basis; prior PASS recorded in `docs/testing/test-results.md` A-04 |

### G.2 Rehearsal sequence

1. **Inventory (not done):** record production server version, extensions, locale/encoding, roles, sizes, connection counts, and retention requirements.
2. **Snapshot:** take a full logical backup with `pg_dump -Fc` plus a media archive; verify dump readability and checksum.
3. **Isolated target:** start a separate Compose project with `postgres:19.0` and a new named volume. Never point it at the live `postgres_data` volume.
4. **Restore:** `pg_restore --no-owner --no-privileges` into a scratch database; remap owners/roles explicitly. Do not run against production.
5. **Schema verification:** compare table/sequence/index/constraint counts; validate all 1115 FKs; compare representative row counts and checksums.
6. **Django verification:** run `manage.py check`, `makemigrations --check --dry-run`, `migrate --plan`, then `migrate --noinput` on the restored snapshot. No migration file may be rewritten or deleted.
7. **Regression:** run the full backend suite against the disposable target database; run API/health/readiness smoke checks and representative HRIS queries.
8. **Rollback:** keep the untouched PG16 snapshot and old image tag; define stop/go criteria and a restore-time objective before any cutover.
9. **Performance smoke:** compare representative payroll/attendance/report queries and index usage; PG19 planner changes may affect slow queries even when tests pass.

### G.3 Decision

PostgreSQL `19.0` is an officially supported target, but the upgrade is **NOT VERIFIED** for this repository. PG16 remains supported until 2028-11-09, so there is no forced deadline. No rehearsal, database creation, or deletion was performed in Phase 4A.1.

---

## H. Horilla reference classification and legal boundary

| Class | Examples | Action | Constraint | Status |
|---|---|---|---|---|
| Product branding | UI titles, README marketing copy, mobile description/app name, entrypoint “Starting Horilla HR”, gunicorn `proc_name="horilla-hrms"` | Rebrand to HRIS Management in controlled commits | Do not touch legal notices or historical docs that describe provenance | PARTIAL |
| Runtime/API contract | `product:"horilla"`, mobile product checks, `DJANGO_SETTINGS_MODULE`, `HORILLA_*` env vars, cache prefix, command names, template/static namespaces | Preserve now; add compatibility shims and additive fields | No value change without API/mobile approval | FAIL for independence |
| Legacy internal namespace | `backend/horilla`, `horilla_*` app labels, `AUTH_USER_MODEL`, import paths, migration app labels | Preserve as technical namespace | No mass rename | PASS (plan) |
| Historical migration references | Applied migrations, table names, content types, permissions, FK targets | Never rewrite or delete; document as legacy identity | Data integrity and upgrade path | PASS (constraint) |
| Legal/license/attribution | Root/backend/mobile `LICENSE`, `NOTICE.md`, `UPSTREAM.md`, Ionicons MIT notices, django-notices BSD notice, copyright headers | Preserve verbatim; add HRIS ownership statements separately | Do not remove Horilla attribution to satisfy branding goals | PASS (current), HIGH if violated |
| Open legal item | Plus Jakarta Sans and JetBrains Mono bundled fonts have no upstream license notice | Resolve before distribution of compiled mobile artifacts | Requires license evidence/approval | FAIL before release |

**Rule for Phase 4B:** classify before replacing. No global search-and-replace. Legal and migration-history references stay even if the external product becomes HRIS Management.

---

## I. Remaining blockers and user decisions

| # | Blocker/decision | Why it blocks | Recommendation | Status |
|---:|---|---|---|---|
| 1 | Authorize Phase 4B at all | Prior gate is NOT READY; no new implementation decision was given | Keep gate closed until explicit approval | NOT VERIFIED |
| 2 | API/mobile identity contract | Backend `product:"horilla"` is checked before credentials | Approve staged additive → opt-in → rollout → deprecation plan; no backend-only rename | FAIL |
| 3 | Python policy | 3.14.x is conservative but unvalidated; 3.15 blocked by project policy/model coupling, not spaCy metadata alone | Approve 3.14.x as target after dependency work; defer 3.15 decision | PARTIAL |
| 4 | Dependency remediation | Multiple declared support blockers for Django 6.1/Python 3.14 | Authorize a later staged dependency phase; no package removal/replacement without evidence | FAIL |
| 5 | Internal namespace strategy | App labels/user model/migrations are migration-critical | Approve preserving internal `horilla` namespace for v1.0.0 and using facades | PARTIAL |
| 6 | Legal boundary | Required notices vs branding strings must be distinguished | Approve classification in Section H; preserve all notices | PARTIAL |
| 7 | Dirty worktree handling | 10 unrelated changes plus audit report must remain untouched | Leave untouched; scoped commits only; no stash/clean | PARTIAL |
| 8 | PostgreSQL target | PG19 valid but un-rehearsed; PG16 still supported | Approve rehearsal plan; do not change Compose image without PASS | PARTIAL |
| 9 | Full-suite baseline | See Section B | FAIL | Complete: 3057 executed, 3044 pass, 11 fail, 1 error, 1 expected failure, 0 skips, exit 1, normal completion; 11 locale-driven cases and 1 local artifact; see Phase 4A.2. |

---

## J. Phase 4B small-commit implementation sequence (proposal only)

Each commit must be one concern, include focused tests, preserve the dirty worktree, contain no migration edits, and avoid dependency/Docker/DB changes.

| Commit | Scope | Includes | Excludes | Gate |
|---:|---|---|---|---|
| B0 | Decision record | Approve identity/namespace/legal/worktree decisions from Section I | Code changes | User approval |
| B1 | Identity facade | Add first-party identity/version source; re-export from legacy `horilla.__version__`; tests | Changing existing health values | Tests PASS |
| B2 | Additive health fields | Add `product_id`/`brand` without altering `product` or `api`; contract tests | Changing `product:"horilla"` | Tests PASS |
| B3 | Environment aliases | Prefer `HRIS_*`, fall back to `HORILLA_*`; tests for both | Removing legacy env vars | Tests PASS |
| B4 | User-facing branding | Centralized HRIS display name in templates/docs via `hris_branding`; preserve notices | Legal files, migration text, internal identifiers | Tests + diff review |
| B5 | Mobile opt-in support (separate approval) | New mobile build accepts both values and sends opt-in header | Forced cutover | Mobile tests + inventory plan |
| B6 | Legacy deprecation (later) | Flip default product only after inventory/approval | Removing fallback before rollout | Explicit approval |

**Not in Phase 4B:** Django/Python upgrades, dependency replacements, PostgreSQL image changes, app-label renames, `AUTH_USER_MODEL` changes, migration edits, production data operations.

---

## K. Final readiness matrix and gate

| Gate | Finding | Status | Severity |
|---|---|---|---|
| Git baseline safe/understood | `main@f1107e49`, synced with origin, dirty files preserved, no destructive operations | PASS | LOW |
| Prior audit blockers reconciled | Eight blockers analyzed; technical plans provided where possible; decisions still open | PARTIAL | HIGH |
| Full backend test baseline | Complete evidence; not green | 3057 executed / 3044 pass / 11 fail / 1 error / 1 expected failure / 0 skips / exit 1 / normal completion | HIGH |
| `horilla_api` count discrepancy | 150 → 152 explained by `659c6da4`; current module counts sum to 152 | PASS | LOW |
| Dependency inspection | Every `requirements.txt` entry and `pyproject.toml` inspected; no upgrades made | PASS (inspection) | LOW |
| Django `6.1.4` target validity | Official target supported, but ecosystem declarations block immediate adoption | PARTIAL | CRITICAL |
| Python `3.14.x` target validity | Officially supported by Django/DRF; current pins have cp314 wheels; runtime not executed; project spaCy policy stale but unresolved | PARTIAL | HIGH |
| PostgreSQL `19.0` target validity | Officially supported major; current PG16 still supported; rehearsal not executed | PARTIAL | HIGH |
| Internal namespace preservation | Clear no-rename strategy; verify app labels/user model/migrations/content types unchanged | PASS (plan) | CRITICAL if violated |
| Mobile/API transition | Backward-compatible staged design; no current value change; no deployed inventory | PARTIAL | CRITICAL |
| Legal boundary | Classification defined; notices preserved; font license item still open | PARTIAL | HIGH |
| Phase 4B authorization | No new implementation decision approved | FAIL | CRITICAL |

### Final decision gate

**NOT READY FOR PHASE 4B**

Rationale: the technical plans reduce uncertainty, but unresolved user decisions (API/mobile identity, Python policy, internal namespace, legal boundary, dirty-worktree handling), unsupported target-stack dependency metadata, an unrehearsed PG19 upgrade, and the outstanding full-suite baseline prevent implementation authorization. This report deliberately stops before Phase 4B.

### Sources fetched on 2026-12-15

- Django download/support table: <https://www.djangoproject.com/download/>
- Django 6.1 release notes: <https://docs.djangoproject.com/en/6.1/releases/6.1/>
- Django installation FAQ: <https://docs.djangoproject.com/en/6.1/faq/install/>
- Python downloads: <https://www.python.org/downloads/>
- PostgreSQL versioning policy: <https://www.postgresql.org/support/versioning/>
- Django REST framework requirements: <https://www.django-rest-framework.org/>
- PyPI JSON metadata API: `https://pypi.org/pypi/<package>/<version>/json`

**Stop condition met:** report produced; no Phase 4B implementation, no source/config/dependency/Docker/DB/migration/mobile changes, no staging, no commit, no push.
