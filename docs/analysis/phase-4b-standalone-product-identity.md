# Phase 4B Standalone Product Identity

## Verdict

PASS (Phase 4B scoped implementation complete; no Phase 4C started)

Phase 4B establishes the external product identity as **HRIS Management 1.0.0** through a centralized compatibility facade and minimal approved user-facing branding updates. Internal Horilla package/app/runtime contracts remain unchanged.

## Scope / Constraints Applied

- Git safety: no `git add .`/`-A`, no push, no reset/clean/restore/stash/rebase/amend/squash/force-push, no migration-history rewrite. Pre-existing dirty deferred groups left untouched.
- No Django/Python/PostgreSQL upgrades, no dependency replacement/bulk updates, no Docker branding changes, no env-var alias rollout, no schema/migration changes, no production DB operations.
- Compatibility preserved: `horilla` package, `DJANGO_SETTINGS_MODULE=horilla.settings`, `ROOT_URLCONF=horilla.urls`, `WSGI_APPLICATION=horilla.wsgi.application`, `horilla_*` app labels, DB table/content type names, `AUTH_USER_MODEL=horilla_auth.HorillaUser`, existing migrations/permission IDs, API version, mobile auth compatibility.
- Health contract preserved unchanged: `GET /health/` returns `{"status":"ok","product":"horilla","api":1}`.
- No mobile identity change, no legacy API field deprecation/removal, no Phase 4C+.

## B0 - Architecture Decision (recorded)

Recorded in `docs/analysis/phase-4b-architecture-decisions.md` (commit `74a39fac`).

- Approved/implemented direction: external identity `HRIS Management 1.0.0`; internal namespace preservation; health contract unchanged; legal/attribution preserved; no mass rename.
- Proposed/pending (not implemented): additive API identity fields (ADR A/B2), `HRIS_*` env alias rollout (B3), mobile canonical identity rollout/deprecation, font-license evidence.

## B1 - Centralized Product Identity Facade

### Canonical source

- Added `backend/hris_management/product.py` (new canonical product metadata module):
  - `PRODUCT_NAME = "HRIS Management"`
  - `PRODUCT_VERSION = "1.0.0"`
  - `__version__ = PRODUCT_VERSION` (backward-compatible alias)
  - `API_VERSION = 1` (unchanged contract version)

- Added `backend/hris_management/__init__.py` re-export facade.

### Compatibility facade / internal consumers

- Converted `backend/horilla/__version__.py` to a backward-compatible re-export facade that delegates to `hris_management.product` (no import-path break for existing `from horilla.__version__ import ...`).
- Updated `backend/horilla/__init__.py` to expose `PRODUCT_NAME`/`PRODUCT_VERSION` (additive, compatible).
- Updated `backend/horilla/urls.py` to import `API_VERSION` from canonical product module; **health payload remains exactly** `{"status":"ok","product":"horilla","api":API_VERSION}`.
- Updated `backend/base/context_processors.py` to source version from canonical module and expose additive template context: `horilla_version`, `product_name`, `product_version` (signed-in UI context only; not exposed on `/health/` or `/ready/`).
- Updated `backend/horilla_api/api_methods/base/capabilities.py` to source `__version__` from canonical module (internal source change only; field name unchanged).
- Updated `backend/horilla/settings/base.py` Sentry release to use `PRODUCT_VERSION` from canonical module (internal telemetry identity; no runtime contract/schema change).

### B1 test

- Added `backend/horilla/tests/test_product_identity.py`:
  - verifies `horilla.__version__` facade exports canonical values
  - verifies product identity values are `HRIS Management` / `1.0.0` / API `1`

## B4 - Minimal User-Facing Branding / Metadata

Approved minimal surfaces updated:

- `README.md`: product title/description updated to HRIS Management 1.0.0; backend layout line clarified as "HRIS Management Django/web application (based on Horilla 2.4.0) + first-party hris_* extensions".
- `backend/hris_branding/services.py`: default branding fallback name changed from `Horilla` to `HRIS Management` (used when no configured branding name exists).
- User-facing templates with explicit Horilla/OpenHRMS branding strings:
  - `backend/templates/403.html` title -> `HRIS Management`
  - `backend/templates/404.html` title -> `HRIS Management`
  - `backend/templates/405.html` title -> `HRIS Management`
  - `backend/templates/reset_send.html` title -> `HRIS Management Dashboard`
  - `backend/templates/initialize_database/horilla_user.html` company label/text -> `HRIS Management`
  - `backend/templates/initialize_database/horilla_user_signup.html` company label/text -> `HRIS Management`
  - `backend/templates/initialize_database/horilla_company.html` company label -> `HRIS Management`
  - `backend/templates/initialize_database/horilla_department.html` company label -> `HRIS Management`
  - `backend/templates/initialize_database/horilla_job_position.html` company label -> `HRIS Management`
  - `backend/templates/demo_database/animation_load_data.html` logo alt -> `HRIS Management`

Not changed (by design): login/forgot/reset/index templates already use dynamic branding (`{{ white_label_company_name }}` / branding include); no mass template rename; no legal/attribution files.

## Explicitly Not Changed

- No changes to `LICENSE`, `NOTICE.md`, `UPSTREAM.md`, third-party attribution, or AGPL/license references.
- No `horilla` package/app/module rename; no migration/app-label/table/content-type renames.
- No `DJANGO_SETTINGS_MODULE` / `ROOT_URLCONF` / `WSGI_APPLICATION` / `AUTH_USER_MODEL` changes.
- No `product` health field rename/value change; no `api` contract change.
- No mobile code/config changes (G3 deferred separately).
- No env-var alias rollout (`HORILLA_*` remains canonical).
- No Docker/infra branding rollout, no schema/migration changes, no dependency/platform upgrades.

## Validation Evidence

Environment note: host Python could not connect to Docker service DNS (`db`); validation was executed inside the running `hris-management-web` container with disposable Django test databases. `db`/`redis` containers were started for connectivity (`docker compose up -d db redis`).

### Targeted tests (PASS)

Command:

```bash
docker compose exec -T web python manage.py test \
  horilla.tests.test_product_identity \
  horilla.tests.test_version_exposed \
  horilla_api.tests.test_health_version \
  horilla_api.tests.test_capabilities \
  --settings=horilla.settings --verbosity 1
```

Result: `Ran 13 tests ... OK` (exit 0).

### Branding module tests (PASS)

Command/log:

```bash
docker compose exec -T web python manage.py test hris_branding --settings=horilla.settings --verbosity 1
# log: /tmp/opencode/phase4b/hris_branding_tests.log
```

Result: `Ran 19 tests ... OK`, `EXIT:0`.

### Django checks (PASS)

- `docker compose exec -T web python manage.py check --settings=horilla.settings` -> exit 0 (`/tmp/opencode/phase4b/django_check.log`)
- `docker compose exec -T web python manage.py makemigrations --check --dry-run --settings=horilla.settings` -> `No changes detected`, exit 0 (`/tmp/opencode/phase4b/makemigrations_check.log`)

### Full backend suite (PASS)

Command/log:

```bash
docker compose exec -T web python manage.py test --settings=horilla.settings --verbosity 1
# log: /tmp/opencode/phase4b/full_suite.log
```

Result: `Ran 3060 tests in 1961.575s`, `OK (expected failures=1)`, `EXIT:0`.

Baseline comparison: Phase 4A.3 baseline was 3058 tests, 0 failures, 0 errors, 0 skipped, 1 expected failure. Current run is 3060 (+2 new product-identity facade tests), 0 failures, 0 errors, 0 skipped, 1 expected failure.

## Deferred / Not In Scope

- `docs/analysis/backend-ci-residual-remediation.md` (G2b) remains uncommitted/deferred: contains literal `DB_INIT_PASSWORD` command example requiring redaction/explicit owner authorization.
- 62 mobile worktree entries (G3: 61 modified `mobile/horilla_mobile/**` + untracked `mobile/horilla_mobile/devtools_options.yaml`) remain uncommitted/deferred: unresolved `any` dependency policy, duplicate imports in `app.dart` and `sign_in_screen_test.dart`, pubspec lock SDK-floor bumps, no Flutter analyze/test evidence.
- ADR A/B2 additive API identity fields and any mobile identity/auth/bootstrap change remain pending explicit approval + deployed-client inventory.
- B3 `HRIS_*` env alias rollout remains pending explicit approval.
- Font-license evidence for bundled fonts remains unresolved.
- Phase 4C+ not started.

## Final Git State

- Branch: `main` (in sync with `origin/main` before local Phase 4B commits; no push performed)
- Pre-existing deferred dirty files remain untouched: G2b + G3 (63 porcelain entries before Phase 4B code changes).
- Phase 4B changes were committed as logical groups with explicit paths (see git log/status in final handoff).
