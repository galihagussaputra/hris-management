# Test Results — HRIS Management

Evidence log. Statuses: **PASS**, **CONDITIONAL PASS**, **FAIL**, **NOT TESTED**. Updated 2026-11-30. A CONDITIONAL PASS is never reported as a PASS.

## 1. Phase 0 / foundation evidence

| ID | Check | Command | Evidence | Status |
|---|---|---|---|---|
| F-01 | Upstream refs verified | `git ls-remote` + GitHub API + local clone inspection | Backend `2.4.0` / `6c15617b8297b7a6775daa6c29aefcc48b1eb29f`; mobile `master` / `ae33dbf70668d2176b3689ea5a0f70f4d062ba96`. Recorded in `docs/architecture/initial-assessment.md` | PASS |
| F-02 | Audit inventories written | Source inspection | Six required Phase 0 docs plus `docs/api/route-inventory.tsv` exist and cite file/line evidence | PASS |
| F-03 | Backend dependencies install | `pip install -r backend/requirements.txt` in Python 3.12 venv | Exit 0; Django 5.2.19, DRF 3.18.3, SimpleJWT 5.5.1 installed (`/tmp/opencode/pip-install-2.log`, re-run 2026-11-30 after environment reset) | PASS |
| F-04 | Django system check | `python manage.py check` from `backend/` | `System check identified no issues (0 silenced).` at 2026-11-30 09:43 local, with the first-party branding app and context processor registered (`/tmp/opencode/check-branding.log`) | PASS |
| F-05 | Migration drift check | `python manage.py makemigrations --check --dry-run` | `No changes detected` at 2026-11-30 09:56 local (`/tmp/opencode/makemig-branding-check.log`) | PASS |
| F-06 | URL resolver inventory | Django `get_resolver()` walk | 696 rows at 2026-11-30: 344 canonical `/api/v1/` (including first-party `api/v1/branding/config/`), 352 deprecated `/api/` alias. Stored in `docs/api/route-inventory.tsv` | PASS |
| F-07 | Development Compose syntax | `docker compose config -q` | Exit 0 using a temporary uncommitted `.env` copied from `.env.example` | PASS |
| F-08 | Production Compose overlay syntax | `docker compose -f docker-compose.yml -f docker-compose.prod.yml config -q` | Exit 0 with the same temporary `.env` | PASS |
| F-09 | Vendored source integrity | `rsync -a` excluding `.git`/`__pycache__` | `backend/` 106 MB, `mobile/` 5.3 MB; upstream LICENSE/CHANGELOG/SECURITY retained; no git metadata copied | PASS |

## 2. Backend test execution

| ID | Check | Command | Status | Notes |
|---|---|---|---|---|
| B-01 | Upstream API test package | `python manage.py test horilla_api --verbosity=1` | **PASS** | 2026-11-30 10:03 local: `Ran 150 tests in 151.914s`, `OK` (`/tmp/opencode/baseline-api-tests-2.log`). Earlier run was cancelled by an environment restart and is not used as evidence. Expected error-level log lines (geopy timeout, invalid latitude, 401/403 assertions) belong to negative test cases; the suite exit code was 0. |
| B-02 | Full backend suite | `python manage.py test` | NOT TESTED | Must run on PostgreSQL 16, not only SQLite |
| B-03 | Clean-database migration apply | `docker compose up --build` then `/health/` and `/ready/` | NOT TESTED | Compose syntax is verified; startup and migration execution are not |
| B-04 | First-party branding tests | `python manage.py test hris_branding --verbosity=1` | **PASS** | 2026-11-30 final re-run: `Ran 17 tests in 24.016s`, `OK` (`/tmp/opencode/branding-tests-final.log`). Covers PNG/SVG validation, XSS/entity rejection, generated 16/32/48/180/ICO variants, cache versioning, reset, public API, shared head template, settings/reset view helpers, and a normalization guard across 34 upstream templates. |
| B-05 | Security isolation tests | targeted permission/isolation suite | NOT TESTED | Required before production gate; see `docs/security/initial-security-assessment.md` |

### Branding test detail (B-04)

Executed with Python 3.12 venv at `/tmp/opencode/audit/venv`, SQLite test database, `MEDIA_ROOT` overridden to a temporary directory:

- `test_valid_png_is_accepted`, `test_extension_must_match_content`, `test_script_in_svg_is_rejected`, `test_external_reference_in_svg_is_rejected`, `test_event_handler_in_svg_is_rejected`, `test_entity_declaration_is_rejected`, `test_safe_svg_is_canonicalized`, `test_theme_color_is_restricted_to_hex` — validator safety.
- `test_png_source_generates_all_required_variants` — verifies generated files are 16×16, 32×32, 48×48, 180×180 and ICO contains all three favicon frames.
- `test_svg_source_is_sanitized_and_rasterized` — verifies the declarative SVG subset is rasterized to generated variants.
- `test_version_increments_and_urls_are_cache_busted` — verifies `?v=` changes after save.
- `test_reset_restores_defaults_and_keeps_usable_icons` — verifies reset restores default theme/color and clears uploads.
- `test_public_api_returns_branding_without_authentication` — `GET /api/v1/branding/config/` returns 200 with cache-busted URLs.
- `test_shared_head_template_uses_context_values` — verifies the one include emits theme color and 48×48 icon.
- `test_no_upstream_template_owns_favicon_markup` — scans all non-first-party, non-static HTML and asserts any remaining icon/theme tag is inside a file that includes the shared head.
- `test_settings_view_renders_preview`, `test_reset_view_restores_defaults` — direct view tests via `RequestFactory` (the upstream `SESSION_COOKIE_SECURE=True` non-DEBUG default prevents cookie-based test-client logins).

## 3. Mobile test execution

| ID | Check | Command | Status | Notes |
|---|---|---|---|---|
| M-01 | Flutter version | `flutter --version` | NOT TESTED | Flutter SDK is not installed in this build environment |
| M-02 | Dependency resolution | `flutter pub get` | NOT TESTED | Blocked by M-01 |
| M-03 | Format check | `dart format --output=none --set-exit-if-changed lib test tool` | NOT TESTED | Blocked by M-01 |
| M-04 | Analyzer | `flutter analyze` | NOT TESTED | Blocked by M-01 |
| M-05 | Unit/widget tests | `flutter test` | NOT TESTED | 32 upstream test files inventoried; not executed locally |
| M-06 | Android APK/AAB build | Flutter build command in CI | NOT TESTED | No build artifacts or signing config in upstream checkout |
| M-07 | iOS build | Flutter/Xcode build in CI | NOT TESTED | iOS bundle id and signing require project decisions |

## 4. API / end-to-end evidence

| ID | Check | Status | Notes |
|---|---|---|---|
| A-01 | Mobile ↔ backend 2.4.0 contract tests | NOT TESTED | Phase 4 gate; see `docs/api/mobile-api-mapping.md` |
| A-02 | 15 end-to-end scenarios (E2E-01…E2E-15) | NOT TESTED | Scenarios will be enumerated and executed in Phase 5 |
| A-03 | Branding reload/logout/login/restart checks | NOT TESTED | Automated unit/API coverage exists (B-04); full browser/mobile reload not yet executed |
| A-04 | Backup/restore drill | NOT TESTED | Phase 6 gate |

## 5. Notes on the runtime warnings

`manage.py check` and the URL dump emit two warnings from upstream:

- `RuntimeWarning: Accessing the database during app initialization is discouraged.` — produced during app `ready()` imports.
- `WARNING horilla.config [-] Database is empty. Using default LDAP settings.` — expected on a fresh SQLite database with no configuration rows.

These are recorded, not suppressed. They must be re-evaluated when running against the production PostgreSQL database.
