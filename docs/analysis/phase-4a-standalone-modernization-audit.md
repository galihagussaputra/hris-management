# Phase 4A — HRIS Management Standalone Transformation, Platform Modernization & v1.0.0 Readiness Audit

**Status:** Audit only (no implementation).  
**Date:** 2026-12-15 (local audit execution: 2026-12-15T13:45:50+07:00).  
**Repository:** `D:\docker\hris-management` (WSL path `/mnt/d/docker/hris-management`).  
**Branch/HEAD:** `main` @ `f1107e49` (`fix(movement): enforce same-day and lifecycle eligibility rules`).  
**Decision gate:** **NOT READY FOR PHASE 4B** (see Section S / Final Decision Gate).

> This audit records evidence from repository inspection and official version pages fetched on 2026-12-15. It does **not** upgrade Django/PostgreSQL, does **not** remove Horilla references, does **not** modify dependencies/Docker/DB/migrations, and does **not** commit or push.

---

## A. Git and Repository Baseline

| Check | Evidence | Result | Severity |
|---|---|---|---|
| Actual repository path | `pwd` => `/mnt/d/docker/hris-management` | PASS | LOW |
| Branch / HEAD | `git branch --show-current` => `main`; `git rev-parse --short HEAD` => `f1107e49`; `git log -5` shows Phase 3 commits through `f1107e49` | PASS | LOW |
| Phase 3E commit present locally | `f1107e49` is HEAD | PASS | LOW |
| Phase 3E commit present on origin | `git ls-remote --heads origin main` => `f1107e498d6fd7483e31a877fd0faf85ce543df9`; `git branch -a --contains f1107e49` includes `remotes/origin/main` | PASS | LOW |
| Local/remote status | `git status -sb` => `## main...origin/main` (no ahead/behind marker shown; same commit as origin/main) | PASS | LOW |
| Remote | `origin https://github.com/galihagussaputra/hris-management.git` | PASS | LOW |
| Working tree clean? | `git status --short` shows 10 pre-existing unrelated changes (not owned by this audit) | FAIL (for clean-start implementation) / recorded | HIGH |
| Staged changes | `git diff --cached --name-only` empty (from prior context; no staging performed by audit) | PASS | LOW |
| Unrelated modified files (preserve) | `docs/analysis/backend-ci-fix.md`, `docs/testing/test-results.md`, `mobile/horilla_mobile/.gitignore`, `mobile/horilla_mobile/pubspec.lock` | NOTED | MEDIUM |
| Unrelated untracked files (preserve) | `docs/analysis/backend-ci-residual-failures.md`, `docs/analysis/backend-ci-residual-remediation.md`, `docs/analysis/phase-2-final-verification.md`, `docs/analysis/phase-3a-organization-design.md`, `docs/analysis/rebranding-audit.md`, `mobile/horilla_mobile/devtools_options.yaml` | NOTED | MEDIUM |
| Destructive actions | None performed (no reset/clean/restore/stash/rebase/amend/squash/force-push/delete) | PASS | CRITICAL |

**Audit safety statement:** No code, dependency, Docker, DB schema, migration, or configuration implementation changes were made. Only this audit report file was created under `docs/analysis/`.

---

## B. Current Technology Stack (Observed)

| Layer | Observed | Evidence | Result |
|---|---|---|---|
| Backend framework | Django 5.2.9 (pin) | `backend/requirements.txt` (`Django==5.2.9`) | PASS (known) | 
| Python (runtime image/CI) | Python 3.12 | `backend/Dockerfile` `FROM python:3.12-slim`; `.github/workflows/backend.yml` `python-version: "3.12"` | PASS |
| Python (declared support) | 3.12/3.13/3.14 (3.15 blocked by spacy note) | `backend/requirements.txt` header; `backend/pyproject.toml` `requires-python = ">=3.10,<3.15"` | PARTIAL (conflicts with "latest stable Python") |
| PostgreSQL (Docker/CI) | PostgreSQL 16-alpine | `docker-compose.yml`, `docker-compose.prod.yml`, `.github/workflows/backend.yml` use `postgres:16-alpine` | PASS (current) |
| DB driver | psycopg2-binary 2.9.11 | `backend/requirements.txt` | PASS (current) |
| Cache/broker | Redis 7-alpine | `docker-compose.yml`/prod | PASS |
| API framework | Django REST Framework 3.18.3 | `backend/requirements.txt` | PASS |
| Auth JWT | djangorestframework-simplejwt 5.5.1 | `backend/requirements.txt` | PASS |
| WSGI server | gunicorn 25.3.0 | `backend/requirements.txt`, Docker CMD | PASS |
| Frontend/mobile | Flutter app `horilla_mobile` 2.0.0+17, Dart SDK ^3.9.0 | `mobile/horilla_mobile/pubspec.yaml` | PASS (known) |
| DB config default | SQLite fallback; Postgres via `DATABASE_URL` | `backend/horilla/settings/base.py` | PARTIAL (dev convenience; prod must be Postgres) |
| App version source | `backend/horilla/__version__.py` => `__version__ = "2.4.0"`, `API_VERSION = 1` | file contents | PARTIAL (Horilla-era versioning) |

**Baseline tests (evidence from existing docs, not re-run in this audit):** `docs/testing/test-results.md` records hris_branding 19 PASS, horilla_api 150 PASS, protected-media 2 PASS, backup/restore drill PASS, fresh-volume startup PASS; backend CI remote run `46373906815` FAIL (pre-fix context) and mobile workflow PASS for referenced runs. This audit did **not** re-execute these tests.

---

## C. Complete Horilla Reference Inventory (Evidence-Based Summary)

### C.1 Quantitative footprint

| Area | Files containing "horilla" (case-insensitive, file-name scan) | Classification | Severity |
|---|---:|---|---|
| `backend/` | 1612 | Mixed (branding/runtime/architecture/historical) | CRITICAL |
| `mobile/` | 83 | Product/runtime coupling + branding | CRITICAL |
| `docs/` | 19 | Legacy/historical docs | MEDIUM |
| `.github/` | 1 | CI identity coupling | MEDIUM |
| `infrastructure/` | 0 | PASS | LOW |
| `scripts/` | 0 | PASS | LOW |
| Root files | 4 (`README.md`, `Makefile`, `NOTICE.md`, `UPSTREAM.md`) | Branding/legal/historical | HIGH |
| **Total (files)** | **1719** (area scan) / 7831 matching lines in backend grep | — | CRITICAL |

*Method:* `grep -RIl "horilla"` by area (2026-12-15). This is an inventory indicator; not every occurrence requires renaming.

### C.2 Key identity/coupling hotspots (must-review)

| Location | Evidence | Classification | Severity |
|---|---|---|---|
| Django project package/name | `backend/horilla/` package; `manage.py`, `wsgi.py`, `asgi.py`, `settings` all use `horilla.settings` / `horilla.wsgi` | ARCHITECTURAL COUPLING / RUNTIME DEPENDENCY | CRITICAL |
| URL/config health identity | `backend/horilla/urls.py` returns `{"status":"ok","product":"horilla","api":API_VERSION}` | PRODUCT BRANDING + API CONTRACT | CRITICAL |
| Version source | `backend/horilla/__version__.py` = `2.4.0`, comment says "Horilla HR product version" | PRODUCT BRANDING / VERSIONING | HIGH |
| Settings/env naming | `HORILLA_ENV`, `HORILLA_SKIP_RELEASE_TASKS`, `HORILLA_REQUIRE_SCHEDULER`, `HORILLA_TRUSTED_PROXIES` in settings/compose/entrypoint/CI | ARCHITECTURAL COUPLING | HIGH |
| App labels/modules | `horilla_*` apps in INSTALLED_APPS (`horilla_auth`, `horilla_api`, `horilla_audit`, etc.) and many imports | ARCHITECTURAL COUPLING / MIGRATION-HISTORICAL | CRITICAL |
| Auth user model | `AUTH_USER_MODEL = "horilla_auth.HorillaUser"` | HISTORICAL DB/MIGRATION REFERENCE + RUNTIME | CRITICAL |
| Templates/static branding | `backend/templates/*` contain "Horilla"/"Horilla HRMS" (login/init/error pages etc.); branding head comments | PRODUCT BRANDING | HIGH |
| Mobile identity | package name `horilla_mobile`, description "Horilla HR — your workday, in your pocket", Dart imports/keys/assets `horilla_*`, default host `https://hr.demo.horilla.com`, Android/iOS ids `com.cybrosys.horilla*` | PRODUCT BRANDING + RUNTIME/API CONTRACT | CRITICAL |
| Mobile API contract check | `mobile/.../auth_api.dart` expects `body['product'] == 'horilla'` and contract int; health probe depends on backend product string | RUNTIME DEPENDENCY (API contract) | CRITICAL |
| Docker/entrypoint/gunicorn | entrypoint echoes "Starting Horilla HR..."; gunicorn `proc_name = "horilla-hrms"`; compose env names `HORILLA_*` | PRODUCT BRANDING / OPS IDENTITY | MEDIUM |
| Docs | README/NOTICE/UPSTREAM/analysis docs contain Horilla provenance and branding | LEGACY REFERENCE / REQUIRED LEGAL ATTRIBUTION (mixed) | HIGH |
| Upstream vendored app code | 1600+ backend files under vendored Horilla-derived apps contain Horilla identifiers/import paths | HISTORICAL/ARCHITECTURAL (do not mass-rename blindly) | CRITICAL |
| DB table/migration history | migrations exist under `horilla_*` apps; historical migration names/labels | HISTORICAL DATABASE/MIGRATION REFERENCE | CRITICAL |

### C.3 Classification totals (planning-level)

| Classification | Count (estimated findings/groups) | Handling |
|---|---:|---|
| PRODUCT BRANDING | ~120+ user-facing/doc/mobile identity items (plus many template strings) | Replace with HRIS Management identity in controlled phases |
| RUNTIME DEPENDENCY | ~30+ concrete runtime contracts (settings module, env vars, health product, mobile product check, container startup names) | Decouple/compat-shim with tests |
| ARCHITECTURAL COUPLING | High (project package `horilla`, app labels `horilla_*`, imports, AUTH_USER_MODEL) | Requires staged migration strategy; do not big-bang rename |
| LEGACY REFERENCE | Docs/analysis/history | Clean/update; keep historical accuracy where needed |
| REQUIRED LEGAL ATTRIBUTION | LICENSE/NOTICE/UPSTREAM/third-party notices | Preserve required notices; add HRIS Management ownership clarity |
| HISTORICAL DATABASE/MIGRATION REFERENCE | All existing migration/app labels/table histories | Preserve; only change with explicit safe migration strategy |

**Finding C (inventory completeness):** PARTIAL. Inventory is evidence-based and covers all major areas, but a line-by-line disposition for all 1719 files is not practical in this audit pass; hotspots and rules are identified. Severity: HIGH.

---

## D. Product Branding Removal Plan (No changes applied)

| Item | Current evidence | Target | Risk | Classification | Severity |
|---|---|---|---|---|---|
| Product name in README/docs | `README.md` says "based on the official Horilla..." | Reframe as HRIS Management; keep attribution section | Medium (legal wording) | PRODUCT BRANDING / LEGAL | HIGH |
| Login/init/error templates | `backend/templates/*` include "Horilla/HRIS HRMS" titles/alt text | HRIS Management branding via centralized branding | Medium | PRODUCT BRANDING | HIGH |
| Health endpoint product | `product":"horilla"` in `urls.py` | `hris-management` (or approved contract) with mobile compat window | High (mobile contract) | RUNTIME/API CONTRACT | CRITICAL |
| `__version__`/comments | "Horilla HR product version", 2.4.0 | Central HRIS version source (`1.0.0` target at release phase) | Medium | VERSIONING | HIGH |
| Mobile app name/desc/assets | `horilla_mobile`, Horilla logo/strings/default host | HRIS Management app identity; staged | High | PRODUCT BRANDING | HIGH |
| Docker/entrypoint messages | "Starting Horilla HR...", `horilla-hrms` | HRIS Management names/messages | Low/Med | OPS BRANDING | MEDIUM |
| Email/notification/PDF/export text | Not exhaustively enumerated in this pass | Search-and-review by category before rename | High (unknown spread) | NOT VERIFIED | HIGH |

**Rule:** Do not mass-replace "Horilla" strings. Each change must be classified (branding vs runtime vs legal vs migration history).

---

## E. Runtime Dependency Decoupling Plan

| Dependency | Evidence | Safe direction | Risk | Status |
|---|---|---|---|---|
| Django settings module path `horilla.settings` | manage.py/wsgi/asgi/entrypoint assumptions | Introduce `hris_management` settings package shim re-exporting existing settings, then migrate entrypoints gradually | High | FAIL (currently coupled) |
| Project package `horilla` | core package owns settings/urls/wsgi/asgi/middleware/hooks | Long-term package rename/restructure; short-term keep package but de-brand behavior | Critical | FAIL |
| `horilla_*` app labels/imports | INSTALLED_APPS + imports across codebase | **Do not rename app labels** without migration/table/content-type strategy; treat as architectural legacy namespace initially | Critical | FAIL |
| `AUTH_USER_MODEL = horilla_auth.HorillaUser` | settings base | Keep stable; renaming breaks migrations/FKs/content types | Critical | FAIL (immutable for now) |
| API `product":"horilla"` | backend + mobile check | Add compatibility (accept both / versioned capability field) before removing old value | Critical | FAIL |
| `HORILLA_*` env vars | compose, entrypoint, settings, CI | Support dual-read (`HRIS_*` preferred, `HORILLA_*` fallback) then deprecate | High | PARTIAL |
| Gunicorn/entrypoint naming | gunicorn.conf.py/entrypoint.sh | Safe to rename after smoke tests | Low | PARTIAL |
| Upstream-specific packages (`horilla-*-*` git deps) | requirements.txt has `horilla-generated-files`, `django-horilla-auditlog` | Evaluate replace/fork/vendor-pin under HRIS ownership; verify licenses | High | PARTIAL |

**No runtime decoupling performed.**

---

## F. Architecture Independence Assessment

| Area | Assessment | Result | Severity |
|---|---|---|---|
| Settings architecture | Centralized in `horilla/settings/*` with HRIS first-party `hris_management.py` already added; good seam exists | PARTIAL | HIGH |
| First-party HRIS apps | `hris_branding`, `hris_organization`, `hris_employee`, `hris_movement` are isolated first-party apps | PASS | LOW |
| Core framework ownership | Core bootstrapping still Horilla-named (`horilla` project package, middleware, urls, version) | FAIL | CRITICAL |
| URL configuration | Mixed: core under `horilla/urls.py`; HRIS branding appends route in `AppConfig.ready()` | PARTIAL | MEDIUM |
| Auth/permissions | Uses Django auth + `horilla_auth.HorillaUser` and existing permission model | PARTIAL (stable but coupled) | CRITICAL |
| Templates/frontend | Branding centralized partly via `hris_branding` head include, but many templates still carry Horilla text | PARTIAL | HIGH |
| API framework | DRF/SimpleJWT in place; health contract Horilla-branded | PARTIAL | HIGH |
| Background jobs | APScheduler + `run_scheduler` command; scheduler status wired to readiness | PASS (functional) / naming coupled | MEDIUM |
| DB/storage/static/media | Standard Django + WhiteNoise + media volume; cache key prefix `horilla` | PARTIAL | MEDIUM |
| Deployment/startup | Dockerized; release-task guard exists; env naming Horilla-specific | PARTIAL | MEDIUM |

**Conclusion:** HRIS Management has meaningful first-party HRIS modules, but the application is **not yet architecturally independent** from Horilla naming/runtime contracts.

---

## G. Legal and License Compliance

| Item | Evidence | Assessment | Severity |
|---|---|---|---|
| Root LICENSE | LGPL-2.1 text present (`LICENSE`) | PASS (present) | CRITICAL |
| Backend LICENSE | LGPL-2.1 present (`backend/LICENSE`) | PASS | HIGH |
| Mobile LICENSE | LGPL-2.1 present (`mobile/LICENSE`) | PASS | HIGH |
| NOTICE | `NOTICE.md` present (Horilla attribution/modifications) | PASS (attribution exists) | HIGH |
| UPSTREAM | `UPSTREAM.md` present with upstream versions/policy | PASS | HIGH |
| Third-party dependency licenses | Not fully inventoried in this audit | NOT VERIFIED | HIGH |
| Rebranding legal risk | Removing Horilla branding from UI/docs is plausible, but required copyright/license notices must remain | PARTIAL | CRITICAL |
| "Independent product" claim risk | Must not imply all code is original; must document retained third-party/upstream-derived components | PARTIAL | HIGH |

**Required legal rules (for Phase 4B+):** keep LGPL/license/notice files as required; preserve copyright notices; add clear HRIS Management ownership/modification statement; do not remove attribution to comply with appearance-only independence.

---

## H. Django 6.x Compatibility Matrix (Official sources, fetched 2026-12-15)

| Candidate | Version (exact) | Official source | Release/support evidence | Compatibility notes | Decision | Severity |
|---|---|---|---|---|---|---|
| Django 6.1 (latest stable 6.x) | **6.1.4** | https://www.djangoproject.com/download/ (fetched 2026-12-15) | Supported; 6.1.4 latest; mainstream support until April 2027; extended support until December 2027 (per Django download page) | Supports Python 3.12/3.13/3.14 per Django 6.1/6.0+ FAQ ecosystem; DRF supports Django 6.1 | **CANDIDATE TARGET** | CRITICAL |
| Django 6.0 | 6.0.11 | Django download page | Supported (older 6.x); mainstream support to Aug 4, 2026; extended to Apr 2027 | Viable but not latest 6.x | FALLBACK | MEDIUM |
| Django 5.2 LTS | 5.2.20 | Django download page | LTS, supported to April 2028 | Current major line is closest safe baseline; upgrade path to 6.1 must be staged | BASELINE | HIGH |
| Django 6.2 LTS | (roadmap, not released) | Django download page roadmap | Release April 2027 (future) | **Not selectable now** | REJECT (not released) | CRITICAL |

**Django upgrade assessment:** Current code is on Django 5.2.9. Moving to 6.1.4 requires a staged 5.2 -> 6.0/6.1 compatibility pass, dependency verification (especially DRF/simplejwt/axes/apscheduler/drf-yasg/auditlog/history/corsheaders), and full regression. **NOT VERIFIED** by execution.

---

## I. Python Compatibility Matrix

| Candidate | Exact version (official) | Source | Support/lifecycle (official page evidence) | Django 6.1 compatibility | Project constraints | Decision | Severity |
|---|---|---|---|---|---|---|---|
| Python 3.15 | **3.15.3** (latest) | https://www.python.org/downloads/ (fetched 2026-12-15) | Active bugfix; first released 2026-10-09, EOL 2031-10 (Python downloads page) | DRF states Python 3.15 supported; Django support must be confirmed against Django 6.1 docs/deprecations during implementation | **Blocked by project dependency constraint**: `requirements.txt` states spacy requires <3.15 and is imported at module scope; `pyproject requires-python >=3.10,<3.15` | **NOT SELECTABLE now** | CRITICAL |
| Python 3.14 | 3.14.11 (latest patch shown) | python.org downloads | Bugfix; EOL 2030-10 | Compatible candidate for Django 6.1/DRF | Some compiled deps may need wheels; spacy ecosystem must be validated | CANDIDATE (after dep validation) | HIGH |
| Python 3.13 | 3.13.18 | python.org downloads | Security phase; EOL 2029-10 | Compatible | Safer than 3.14 for compiled deps | CANDIDATE/FALLBACK | MEDIUM |
| Python 3.12 | 3.12.16 | python.org downloads | Security phase; EOL 2028-10 | Compatible | Current runtime/CI; lowest migration risk | **BASELINE / safest immediate** | LOW |
| Python 3.11 | 3.11.18 | python.org downloads | Security phase; EOL 2027-10 | Compatible | Older than current baseline | NOT RECOMMENDED | LOW |

**Conclusion:** "Latest stable Python" (3.15.3) is **not currently compatible** with declared project constraints because of `spacy`/`<3.15`. Latest *compatible* candidate is likely 3.14.x, but requires dependency wheel/behavior validation. **NOT READY** to bump Python without dependency remediation.

---

## J. Dependency Upgrade Matrix (Planning-level; no upgrades performed)

| Package/group | Current | Latest stable (official, where verified) | Compatibility note | Action | Result | Severity |
|---|---|---|---|---|---|---|
| Django | 5.2.9 | 6.1.4 (Django download, 2026-12-15) | Major/minor upgrade with breaking-change review required | UPGRADE (staged) | FAIL (not upgraded) | CRITICAL |
| djangorestframework | 3.18.3 | 3.18.3 visible on PyPI page snippet / docs page shows DRF supports Django 5.2-6.1, Python 3.10-3.15 (2026-12-15 fetch) | Must confirm exact latest patch at implementation time; appears aligned | KEEP/VERIFY | PARTIAL | HIGH |
| psycopg2-binary | 2.9.11 | NOT VERIFIED in this audit | Must confirm Django 6.1/Postgres 19/Python 3.14 support | INVESTIGATE | NOT VERIFIED | HIGH |
| gunicorn | 25.3.0 | NOT VERIFIED | Recheck at implementation | INVESTIGATE | NOT VERIFIED | MEDIUM |
| redis client | 7.4.0 | NOT VERIFIED | Recheck; Redis server is 7-alpine in compose | INVESTIGATE | NOT VERIFIED | MEDIUM |
| django-apscheduler | 0.7.0 | NOT VERIFIED | Scheduler critical; verify Django 6.1 support | INVESTIGATE | NOT VERIFIED | HIGH |
| django-simple-history | 3.11.0 | NOT VERIFIED | Migration/model history sensitive | INVESTIGATE | NOT VERIFIED | HIGH |
| drf-yasg | 1.21.15 | NOT VERIFIED | Historically sensitive on newer Django/Python | INVESTIGATE | NOT VERIFIED | HIGH |
| django-axes | 8.3.1 | NOT VERIFIED | Auth/security critical | INVESTIGATE | NOT VERIFIED | HIGH |
| django-allauth | 65.15.0 | NOT VERIFIED | Auth flows/templates sensitive | INVESTIGATE | NOT VERIFIED | HIGH |
| Pillow | 12.1.1 | NOT VERIFIED | Security-sensitive; wheel availability matters | INVESTIGATE | NOT VERIFIED | MEDIUM |
| spacy | 3.8.14 | NOT VERIFIED | **Known Python <3.15 blocker** | REPLACE/ISOLATE/UPGRADE CAREFULLY | FAIL (for Py3.15 target) | CRITICAL |
| pyjwt | 2.12.1 | NOT VERIFIED | Security-sensitive | INVESTIGATE | NOT VERIFIED | HIGH |
| requests/urllib3/sqlparse | pinned | NOT VERIFIED | Security-sensitive | INVESTIGATE | NOT VERIFIED | HIGH |
| horilla-generated-files (git dep) | git+https://github.com/horilla-opensource/horilla-generated-files.git | N/A (git dependency) | External Horilla-owned dependency; supply-chain/provenance risk | REPLACE/VENDOR-PIN/OWN | FAIL (independence) | HIGH |
| django-horilla-auditlog (git dep) | git+https://github.com/horilla-opensource/django-horilla-auditlog.git | N/A | External Horilla-owned dependency; naming/coupling | REPLACE/FORK/OWN | FAIL (independence) | HIGH |
| Frontend/mobile deps | pubspec.lock present | NOT VERIFIED | Mobile build/regression not run in this audit | INVESTIGATE | NOT VERIFIED | MEDIUM |

**Dependency matrix result:** PARTIAL/NOT VERIFIED. A full per-package latest-version + compatibility audit requires controlled environment checks (pip index / release notes) and test execution. No blind upgrades allowed.

---

## K. PostgreSQL Compatibility and Upgrade Strategy

| Item | Observed / Official | Evidence | Result | Severity |
|---|---|---|---|---|
| Current Postgres (dev/test/docker/CI) | 16-alpine | docker-compose.yml/prod.yml, CI workflow | PASS (observed) | MEDIUM |
| Production Postgres version | Not evidenced in repo | no prod inventory in repo | NOT VERIFIED | HIGH |
| Latest stable major (official) | PostgreSQL **19.0** (current minor 19.0), supported Yes, first release Nov 19, 2026, final release Nov 19, 2031 | https://www.postgresql.org/support/versioning/ (fetched 2026-12-15) | CANDIDATE TARGET | HIGH |
| Also supported majors | 18.7, 17.12, 16.16, 15.20 (14 EOL Nov 12, 2026) | same source | INFO | LOW |
| Current project PG16 support status | PG16 supported until Nov 9, 2028 | same source | PASS (still supported) | LOW |
| DB feature usage | Standard Django ORM/Postgres config; no custom PG extensions identified in quick scan (NOT exhaustive) | settings/requirements | NOT VERIFIED | MEDIUM |
| Migration history | Contains historical migrations incl. horilla_* and hris_*; migration files must not be rewritten | repo structure | PASS (constraint understood) | CRITICAL |

**Upgrade strategy (proposal, not executed):**
1. Inventory prod DB version/extensions/size/roles/locales before any action.
2. Create full backup + restore drill on disposable Postgres 19 target (pg_dump/pg_restore logical path preferred for major upgrade safety/auditability; `pg_upgrade` considered only with exact compatibility rehearsal).
3. Validate Django 6.1 + psycopg/driver + PG19 in CI on disposable DB.
4. Run `migrate`, system checks, full tests, and representative data queries on restored snapshot.
5. Keep rollback: retain PG16 snapshot and read-only freeze window plan.
6. Do **not** rewrite migrations, do **not** reset migration history.

**PostgreSQL readiness:** PARTIAL. PG19 is latest stable, but upgrade is not validated in this repo.

---

## L. HRIS Module Functional Integrity Assessment

| Module / area | Evidence present | Test evidence (existing docs) | Assessment | Severity |
|---|---|---|---|---|
| HRIS Branding (`hris_branding`) | App/templates/tests/README present | 19 tests PASS (docs); runtime/API restart/persistence evidence recorded | PASS (baseline) | MEDIUM |
| Organization Structure (`hris_organization`) | App/models/migrations/tests present | 165 tests PASS in Phase 3E evidence | PASS (baseline) | HIGH |
| Employee Management (`hris_employee`) | App/models/migrations/tests present | 46 tests PASS in Phase 3E evidence | PASS (baseline) | HIGH |
| Employee Movement (`hris_movement`) | App/services/models/migrations/tests present; Phase 3E commit | 62 tests PASS in Phase 3E evidence | PASS (baseline) | HIGH |
| Legacy employee module (`employee`) | Present (`backend/employee`) | 37 tests PASS in Phase 3E evidence | PARTIAL (legacy-coupled) | HIGH |
| Horilla API (`horilla_api`) | Present, large surface | 150 tests PASS (prior evidence) | PARTIAL (naming/contract coupling) | HIGH |
| Auth/permissions (`horilla_auth`, base/accessibility) | Present in INSTALLED_APPS | Not fully re-verified now | NOT VERIFIED | CRITICAL |
| Attendance/Leave/Payroll/Recruitment/PMS/Onboarding/Offboarding/Asset/Helpdesk/etc. | Installed apps present | No full-suite execution in this audit | NOT VERIFIED | CRITICAL |
| Organization chart modes A/B/R semantics | Prior Phase 3A/3B work exists; not revalidated in this audit | No UI regression rerun now | NOT VERIFIED | HIGH |
| Cross-module integration (movement -> employee/org/history) | Scenario evidence in Phase 3E summary | PASS for scoped scenario (14/14) | PARTIAL | HIGH |
| Database integrity for all modules post-modernization | Not executed | None | NOT VERIFIED | CRITICAL |

**Critical rule:** No module may be removed/disabled silently. Startup success is insufficient.

---

## M. API and Mobile Compatibility Assessment

| Item | Evidence | Assessment | Severity |
|---|---|---|---|
| API surface exists | 696 routes inventoried historically (`docs/testing/test-results.md` F-06) | PASS (known baseline) | MEDIUM |
| Health contract | Backend returns `product:"horilla"`, `api:1` (`horilla/urls.py`) | PARTIAL (works now, blocks clean rebrand) | CRITICAL |
| Mobile expects Horilla product | `mobile/.../auth_api.dart` checks `body['product'] == 'horilla'` | FAIL for independent rename without compat | CRITICAL |
| Mobile identifiers | `horilla_mobile` package, bundle ids `com.cybrosys.horilla*`, default host `hr.demo.horilla.com`, token keys `horilla.*` | FAIL for standalone identity | HIGH |
| Auth/token behavior | JWT/simplejwt configured; mobile stores tokens locally (code refs) | NOT VERIFIED by runtime test | HIGH |
| Protected media/downloads | Protected media tests passed previously; branding asset exception exists | PARTIAL | MEDIUM |
| API versioning strategy | `API_VERSION = 1` constant exists | PARTIAL (needs HRIS contract policy) | MEDIUM |
| Mobile regression execution | Not run in this audit (Flutter not verified here) | NOT VERIFIED | HIGH |

**Contract-safe proposal:** introduce additive HRIS identity fields (e.g. `product:"hris-management"`, `legacy_product:"horilla"` or dual-accept logic) and migrate mobile before removing `horilla` product check.

---

## N. Docker and CI/CD Modernization Plan

| Item | Evidence | Assessment | Severity |
|---|---|---|---|
| Dev compose | `docker-compose.yml` uses `postgres:16-alpine`, `redis:7-alpine`, `HORILLA_*` envs, web runs migrations/collectstatic | PARTIAL | HIGH |
| Prod compose overlay | `docker-compose.prod.yml` present; uses PG16/Redis7 and HORILLA_* envs | PARTIAL | HIGH |
| Dockerfile | Python 3.12-slim builder+production, gunicorn `horilla.wsgi:application` | PARTIAL | HIGH |
| Entrypoint | Runs migrate/collectstatic; skips with `HORILLA_SKIP_RELEASE_TASKS`; echoes "Starting Horilla HR..." | PARTIAL | MEDIUM |
| CI backend | `.github/workflows/backend.yml` uses Postgres 16, Python 3.12, `HORILLA_ENV=test`, Django checks/tests | PARTIAL | HIGH |
| CI mobile | Flutter workflow exists (separate) | PARTIAL | MEDIUM |
| Image/container naming | compose project `hris-management` (good) but internal env/app names still Horilla | PARTIAL | MEDIUM |
| Version pinning in CI images | uses `postgres:16-alpine`, `redis:7-alpine` floating minor tags | PARTIAL | MEDIUM |
| DB backup/restore script | `scripts/backup_restore_drill.sh` exists; prior drill PASS | PASS (scripted) | MEDIUM |
| Docker runtime validation in this audit | Not executed | NOT VERIFIED | HIGH |

**Plan:** keep compose project name `hris-management`; introduce HRIS env names with backward-compatible fallback; update entrypoint/gunicorn/CI env naming; pin/track selected Postgres/Python images; validate dev+prod overlay after each phase.

---

## O. HRIS Management v1.0.0 Versioning Design (Proposal)

| Item | Proposal | Status | Severity |
|---|---|---|---|
| Single source of truth | Create `backend/hris_management/version.py` (or package metadata module) with `PRODUCT_NAME="HRIS Management"`, `APP_VERSION="1.0.0"`, `API_VERSION=1` (or approved) | NOT IMPLEMENTED | HIGH |
| Legacy compatibility | `horilla.__version__` may import/re-export during transition to avoid breakage | NOT IMPLEMENTED | MEDIUM |
| Health/capabilities | Expose product + app version in authenticated capability endpoint; keep liveness unauthenticated and minimal | NOT IMPLEMENTED | HIGH |
| UI/About | Render from centralized version source | NOT IMPLEMENTED | MEDIUM |
| Release tagging | Git tag `v1.0.0` must match source version; CI/release check recommended | NOT IMPLEMENTED | MEDIUM |
| Current state | `__version__="2.4.0"`, Horilla-branded | FAIL (for 1.0.0 readiness) | HIGH |

---

## P. Database Backup, Migration, Rollback, and Recovery Strategy

| Control | Required action | Current evidence | Status | Severity |
|---|---|---|---|---|
| Pre-change backup | Full logical backup (`pg_dump` custom/plain as approved) + media archive before any modernization | `scripts/backup_restore_drill.sh` exists; prior drill PASS | PARTIAL | CRITICAL |
| Restore drill | Restore to disposable DB and verify row counts/key tables/media | PASS previously (docs) | PASS (baseline drill) | HIGH |
| Migration safety | No migration rewrite/delete/history reset | Explicit constraint; no changes made | PASS | CRITICAL |
| Disposable migration test | Apply migrations on fresh DB for target stack | Not run for Django 6.1/PG19 target | NOT VERIFIED | CRITICAL |
| Rollback plan | Keep pre-upgrade DB snapshot/image tags; documented stop/go criteria | Not formalized for Phase 4B+ | FAIL | CRITICAL |
| Data integrity checks | Counts/checksums for key HRIS tables pre/post | Not defined/executed | NOT VERIFIED | HIGH |
| Production freeze window | Required for cutover | Not defined | NOT VERIFIED | HIGH |

---

## Q. Test Coverage and Baseline Results

| Suite / check | Baseline evidence | Executed in this audit? | Result | Severity |
|---|---|---:|---|---|
| `hris_movement.tests` | 62 PASS (Phase 3E) | No | PASS (baseline) | HIGH |
| `hris_employee.tests` | 46 PASS (Phase 3E) | No | PASS (baseline) | HIGH |
| `hris_organization.tests` | 165 PASS (Phase 3E) | No | PASS (baseline) | HIGH |
| `employee.tests` | 37 PASS (Phase 3E) | No | PASS (baseline) | HIGH |
| `horilla_api.tests` | 150 PASS (docs) | No | PASS (baseline) | HIGH |
| Branding tests | 19 PASS (docs) | No | PASS (baseline) | MEDIUM |
| Base/protected media tests | 2 PASS (docs) | No | PASS (baseline) | MEDIUM |
| Auth/authorization tests | present in codebase, not aggregated here | No | NOT VERIFIED | HIGH |
| Full backend suite | 2778 collected historically; 2763 pass / 13 fail / 1 error / 1 expected failure under one local run context (docs) | No | FAIL (known residuals) | CRITICAL |
| Django checks | PASS in prior runs / CI context had env issues historically | No | PARTIAL | MEDIUM |
| Migration consistency | PASS historically (`makemigrations --check --dry-run`) | No | PARTIAL | HIGH |
| Fresh DB migration apply | PASS in prior fresh-volume drill (PG16/Django 5.2) | No | PASS (baseline only) | HIGH |
| Cross-module integration | 14/14 PASS scoped scenario (Phase 3E) | No | PASS (scoped) | HIGH |
| API regression (full) | Not fully re-run now | No | NOT VERIFIED | HIGH |
| Permission/security tests | Not fully re-run now | No | NOT VERIFIED | CRITICAL |
| UI/browser tests | login screenshot only for Phase 3E; limited | No | NOT VERIFIED | HIGH |
| Mobile tests | Not run | No | NOT VERIFIED | HIGH |
| Docker dev/prod startup | dev evidence exists; prod runtime NOT TESTED | No | PARTIAL | HIGH |
| Backup/restore drill | PASS (docs) | No | PASS (baseline) | HIGH |
| Remote CI (current HEAD) | No push / no new run in this audit | No | NOT RUN | HIGH |

**Test gate conclusion:** baseline evidence exists for key HRIS modules, but full modernization readiness is **NOT VERIFIED/FAILING** due residual full-suite issues, no current full rerun, no mobile/browser/PG19/Django6 validation.

---

## R. Implementation Sequence and Risk Assessment

### Recommended sequence (dependency-aware)

1. **Phase 4A (this audit) — COMPLETE (audit artifact only).** No code changes.
2. **Phase 4B — Repository/Identity Decoupling (low-risk first).**
   - Define HRIS naming/env/version contract with backward-compatible shims.
   - Remove/replace user-facing Horilla branding in templates/docs/mobile UI where safe.
   - Keep legal attribution (LICENSE/NOTICE/UPSTREAM) intact.
   - Add dual-accept API product identity for mobile compatibility.
3. **Phase 4C — Django/Python Modernization (staged).**
   - Build dependency compatibility matrix with exact versions.
   - Resolve spacy/Python blocker (isolate/replace/upgrade path) before Python target.
   - Upgrade Django 5.2.9 -> 6.0.x/6.1.4 in controlled steps; run tests/fix regressions.
4. **Phase 4D — PostgreSQL Modernization.**
   - Rehearse PG16->PG19 on snapshot in disposable env; backup/restore/rollback drills.
   - Validate migrations, performance smoke, integrity checks.
5. **Phase 4E — Full Regression & Integration.**
   - Full backend suite on target stack/PG19; API/mobile/UI/security/browser/docker validation.
6. **Phase 4F — HRIS Management v1.0.0 Release Prep.**
   - Central version 1.0.0, release notes, SOPs, tag/release checklist.

### Key risks

| Risk | Impact | Likelihood | Severity | Mitigation |
|---|---|---|---|---|
| Renaming `horilla` project/app labels breaks migrations/FKs/auth model | Data/model/runtime breakage | High if attempted | CRITICAL | Do not rename app labels/AUTH_USER_MODEL; use shims/adapters |
| Mobile breaks on health/product contract change | Login/bootstrap failure | High | CRITICAL | Dual-accept/compat window + mobile update/test |
| Python 3.15 blocked by spacy | Upgrade dead-end | Confirmed by declared constraint | CRITICAL | Keep <=3.14 until spacy replaced/upgraded/isolated |
| Django 6.1 dependency incompatibilities (drf-yasg/apscheduler/auditlog/etc.) | Runtime/test failures | Medium/High | HIGH | Matrix + staged upgrades + CI |
| PG19 migration/driver issues | Downtime/data risk | Medium | CRITICAL | Snapshot, disposable restore rehearsal, rollback |
| Mass string replacement damages legal/historical references | Compliance/history loss | High if careless | HIGH | Classify each reference before change |
| Residual full-suite failures mask regressions | False confidence | Medium | HIGH | Fix/triage baseline failures before modernization |
| Dirty worktree contaminates release commits | Bad release provenance | Medium | HIGH | Keep unrelated changes untouched; scoped commits only |

---

## S. Final Readiness Verdict

| Gate | Status | Severity | Notes |
|---|---|---|---|
| Git baseline safe/understood | PASS | LOW | main@f1107e49, synced with origin; dirty unrelated files preserved |
| Horilla reference inventory completed (actionable) | PARTIAL | HIGH | Hotspots identified; full per-line disposition still needed during implementation |
| Standalone branding/runtime independence | FAIL | CRITICAL | Core package/env/API/mobile still Horilla-coupled |
| Legal/attribution preserved | PASS (current) | HIGH | LICENSE/NOTICE/UPSTREAM present; must preserve during rebrand |
| Django 6.1.4 target identified | PASS (target selection) | MEDIUM | Upgrade not executed/validated |
| Python latest-compatible target identified | PARTIAL | CRITICAL | 3.15.3 latest but incompatible with spacy constraint; 3.14.x candidate unvalidated |
| PostgreSQL 19 target identified | PASS (target selection) | MEDIUM | Upgrade not executed/validated |
| Dependency matrix complete/validated | FAIL / NOT VERIFIED | CRITICAL | Needs full compatibility validation |
| Full regression green on current baseline | FAIL / NOT VERIFIED | CRITICAL | Known residual suite failures; no rerun this audit |
| Mobile/API compatibility assured for rebrand | FAIL | CRITICAL | Mobile expects `product=="horilla"` |
| Docker/CI modernization ready | PARTIAL | HIGH | Works baseline; identity/env upgrades not planned in detail |
| Backup/restore/rollback release-grade | PARTIAL | CRITICAL | Drill exists; PG19/Django6 rollback plan not rehearsed |

### Final Decision Gate

**NOT READY FOR PHASE 4B**

### Blockers (must be resolved/decided before implementation starts)

1. **Worktree is dirty with unrelated changes** (10 files). Implementation must avoid contaminating them; recommend isolating Phase 4B worktree/commit scope policy.
2. **No approved compatibility contract for mobile/API product rename** (`product:"horilla"` is a runtime contract).
3. **No approved strategy for Horilla-coupled core namespace** (`horilla` package, `horilla_*` app labels, `AUTH_USER_MODEL`) — must use shim/compat strategy; app-label rename is high-risk.
4. **Python target conflict:** latest Python 3.15.3 is blocked by `spacy <3.15` / project constraint; need decision (replace/isolate/keep <=3.14).
5. **Dependency compatibility matrix not validated** for Django 6.1.4 + selected Python + PG19 (especially drf-yasg, django-apscheduler, auditlog, simple-history, axes, allauth, psycopg2-binary, spacy).
6. **Full backend suite baseline is not green** (historical 13 failures/1 error in one context) and was not re-run now; baseline must be stabilized or formally triaged before modernization.
7. **PG19 upgrade not rehearsed** (backup/restore/migration/rollback on disposable snapshot).
8. **Legal attribution plan not formally approved** (what stays in NOTICE/UPSTREAM/LICENSE vs branding removals).

### User decisions required

- Approve API/mobile compatibility approach for changing `product:"horilla"` (dual-accept window vs coordinated release).
- Approve Python target policy: "latest compatible" (likely 3.14.x) vs attempt 3.15.3 by removing/replacing spacy.
- Approve whether `horilla_*` app labels remain as internal legacy namespace in v1.0.0 (recommended) or undergo risky rename/migration project.
- Approve scope boundary for "remove Horilla references" (UI/docs/runtime identifiers only; preserve legal/migration historical references).
- Approve handling of dirty unrelated worktree files during Phase 4B (leave untouched; separate commits).

**Stop condition met:** Audit report produced. No implementation, no upgrades, no refactors, no commits/pushes.
