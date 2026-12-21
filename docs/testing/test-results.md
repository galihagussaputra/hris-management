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
| F-10 | Compose re-validation after runtime fixes | `docker-compose config -q` for dev and prod overlay, 2026-11-30 | Exit 0 for both after adding web-only release-task override, scheduler `depends_on: web: service_healthy` and scheduler healthcheck disable | PASS |
| F-11 | GitHub remote synchronization | `gh auth status`, `gh auth setup-git`, `git ls-remote origin`, `git push -u origin main`, GitHub API | PASS | 2026-11-30: active account `galihagussaputra` (id `48227566`, HTTPS, repo scope) with gh credential helper configured. Remote was empty before push (`size: 0`, no refs). `git push -u origin main` created `main` and set upstream; `git rev-parse main origin/main` both `bf416ffb42ca4047d68ff675007bf9e675ba85b1`; GitHub API returned exactly 2 commits (`f4662d10`, `bf416ffb`). No force push or history rewrite. |

## 2. Backend test execution

| ID | Check | Command | Status | Notes |
|---|---|---|---|---|
| B-01 | Upstream API test package | `python manage.py test horilla_api --verbosity=1` | **PASS** | 2026-11-30 10:03 local: `Ran 150 tests in 151.914s`, `OK` (`/tmp/opencode/baseline-api-tests-2.log`). Earlier run was cancelled by an environment restart and is not used as evidence. Expected error-level log lines (geopy timeout, invalid latitude, 401/403 assertions) belong to negative test cases; the suite exit code was 0. |
| B-02 | Full backend suite | `python manage.py test` | NOT TESTED | Must run on PostgreSQL 16, not only SQLite |
| B-03 | Clean-database migration apply | `docker compose up --build` then `/health/` and `/ready/` | **PASS** | 2026-11-30 runtime verification: built `hris-management-web:latest` (image `b24807eb9afc`, exit 0), started all four dev services (exit 0), applied **329 migrations** including `hris_branding.0001_initial... OK`. `/health/` → 200 `{"status":"ok","product":"horilla","api":1}`; `/ready/` → 200 `{"status":"ok","database":"ok","cache":"ok","scheduler":"ok"}`. Compose syntax (F-07/F-08) was verified earlier; this row now records actual startup. The first startup skipped migrations because the shared `.env` sets `HORILLA_SKIP_RELEASE_TASKS=1`; fixed by overriding it to `"0"` for the web service only in both Compose files. |
| B-04 | First-party branding tests | `python manage.py test hris_branding --verbosity=1` | **PASS** | 2026-11-30 final runtime re-run: `Ran 19 tests in 25.161s`, `OK` (`/tmp/opencode/branding-tests-runtime.log`). Covers PNG/SVG validation, XSS/entity rejection, generated 16/32/48/180/ICO variants, cache versioning, reset, public API, shared head template, settings/reset view helpers, public asset access, hidden-file protection, and a normalization guard across 34 upstream templates. |
| B-05 | Security isolation tests | targeted permission/isolation suite | NOT TESTED | Required before production gate; see `docs/security/initial-security-assessment.md` |
| B-06 | Branding runtime behaviour | live `GET /api/v1/branding/config/` and `GET /login/` | **PASS** | 2026-11-30: created a default profile (`application_name="HRIS Management Runtime Check"`, `theme_color="#123abc"`); API reflected both with generated `/media/hris_branding/...?v=1` URLs; login page emitted `theme-color content="#123abc"` and 16/32/48/ICO favicon tags. After changing the theme to `#456def`, `version` incremented to 2 and all URLs changed to `?v=2`. Generated asset returned 200 `image/png` anonymously; `/media/.generated_secret_key` returned 404. |
| B-07 | Branding persistence across restart | `docker compose restart web` + API recheck | **PASS** | 2026-11-30: API payload after restart was byte-identical to the pre-restart version-2 payload (custom name, `#456def`, `?v=2` URLs), confirming database/media volume persistence. |
| B-08 | Upstream protected-media regression | `python manage.py test base.tests.test_protected_media_hidden_paths --verbosity=1` | **PASS** | 2026-11-30: `Ran 2 tests in 1.463s`, `OK` after adding the narrow `hris_branding/` public prefix (`/tmp/opencode/protected-media-tests.log`). |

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
- `test_generated_branding_asset_is_public`, `test_hidden_media_remains_protected` — regression tests for the 2026-11-30 runtime finding that generated assets were blocked by upstream protected media (log in `UPSTREAM.md`).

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
| A-04 | Backup/restore drill | `scripts/backup_restore_drill.sh` against scratch DB + media volume | **PASS** | 2026-11-30: `COMPOSE=/usr/libexec/docker/cli-plugins/docker-compose BACKUP_DIR=/tmp/opencode/backup-drill ./scripts/backup_restore_drill.sh` exited 0 (`/tmp/opencode/backup-drill-run.log`). `pg_dump`/`pg_restore` into scratch database matched row counts: `django_migrations` 329=329, `hris_branding_brandingprofile` 1=1, `employee_employee` 0=0. Media tar restored into a scratch volume: 6 files matched by path+size. Scratch database and volume were removed afterwards. |
| A-05 | Production overlay runtime | `docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d` | NOT TESTED | Overlay syntax PASS (F-08); runtime needs real secrets/hosts and is a Phase 6 gate. The web image was built before the final protected-media fix and must be rebuilt for production use. |

## 5. Notes on the runtime warnings

`manage.py check` and the URL dump emit two warnings from upstream:

- `RuntimeWarning: Accessing the database during app initialization is discouraged.` — produced during app `ready()` imports.
- `WARNING horilla.config [-] Database is empty. Using default LDAP settings.` — expected on a fresh SQLite database with no configuration rows.

These are recorded, not suppressed. On the 2026-11-30 PostgreSQL runtime they were observed again during initial startup: the LDAP warning appears before migrations populate configuration tables, and the scheduler logged `UndefinedTable` errors while migrations were still running. The latter was fixed by making the scheduler wait for `web: service_healthy`; a recreated scheduler produced clean logs. The app-initialization `RuntimeWarning` is unchanged upstream behaviour and remains recorded as a known risk, not a masked failure.

## 6. Chronological additions — 2026-11-30 (Phase 2 closure review)

These rows are appended, not replacements. Earlier rows above remain the authoritative historical record.

| ID | Check | Command | Status | Notes |
|---|---|---|---|---|
| F-12 | GitHub Actions workflow status | `gh run list --repo galihagussaputra/hris-management --limit 20`; `gh run view 46373906815 --repo galihagussaputra/hris-management --log-failed` | **FAIL** (backend) / PASS (mobile) | For commit `9aa554dd`: Backend quality gates run `46373906815` failed; Mobile quality gates run `46373906819` succeeded. Earlier commit `bf416ffb` showed the same split (`46373388387` backend FAIL, `46373388389` mobile PASS). GitHub authentication/push (F-11) is a separate, successful transport check and must not be reported as CI success. |
| F-13 | Fresh-volume startup with corrected scheduler ordering | `COMPOSE=/usr/libexec/docker/cli-plugins/docker-compose DOCKER_BUILDKIT=0`; original stack `down` without `-v`; isolated project `hris-fresh-check up -d`; `curl` `/health/` and `/ready/`; `psql` migration count; `showmigrations hris_branding`; scheduler `logs | grep UndefinedTable`; web log grep; then isolated `down -v` and original `up -d` | **PASS** | Fresh volumes: 329 migrations; `hris_branding [X] 0001_initial`; web log `Applying hris_branding.0001_initial... OK`, `Successfully created 13 themes.`, `Starting server...`; `/health/` 200 `{"status":"ok","product":"horilla","api":1}`; first `/ready/` poll showed `scheduler:"missing"` then converged to `scheduler:"ok"`; `UndefinedTable NOT FOUND` in scheduler logs. Original four `hris-management_*` volumes preserved; isolated volumes removed; original stack restored and branding payload byte-identical (`HRIS Management Runtime Check`, `#456def`, `?v=2`). |
| F-14 | Backend CI failure root cause | `gh run view 46373906815 --log-failed`; source read of `.github/workflows/backend.yml:26-45`, `backend/horilla/settings/base.py:23,36,38,493-494,678-681`, `backend/horilla/settings/security.py:28-29,51-67` | **CONFIRMED** | `HORILLA_ENV: test` does not avoid production validation because `DEBUG: "0"` makes `is_production_mode()` return True (`security.py:28-29`). Workflow supplies no `ALLOWED_HOSTS` or `DB_INIT_PASSWORD`, so `base.py:681` raises `ImproperlyConfigured` with both defaults rejected. Local `python manage.py check` PASS (F-04) used different settings and is not CI evidence. No regression fix applied in this documentation-only workstream; CI must not be called PASS until a new workflow run succeeds. |

## 7. Chronological additions — 2026-11-30 (backend CI environment fix)

These rows are appended, not replacements. Earlier rows above remain the authoritative historical record.

| ID | Check | Command | Status | Notes |
|---|---|---|---|---|
| CI-01 | CI failure reproduction | `docker-compose exec -e HORILLA_ENV=test -e DEBUG=0 -e SECRET_KEY=<ci-test-key> -e ALLOWED_HOSTS='*' -e DB_INIT_PASSWORD=<documented-default> web python manage.py check` | CONFIRMED | Exit 1 with the exact `ImproperlyConfigured` from run `46373906815`: wildcard `ALLOWED_HOSTS` and documented default `DB_INIT_PASSWORD` rejected because `DEBUG=0` forced production mode despite `HORILLA_ENV=test`. The local container had masked this by injecting real `.env` values. |
| CI-02 | Environment regression tests | `python manage.py test horilla.tests.test_settings_environment --verbosity=2 --noinput` under CI-like env | **PASS** | 16 tests OK on first run (6.959s) and again after the final review (6.202s). Covers test/DEBUG=0, test/DEBUG=1, development, production valid, production wildcard hosts, production insecure DB password, production missing secret, unset/unknown mode fail-closed, and no environment mutation between tests. |
| CI-03 | CI-like system check + migration drift | `python manage.py check`; `python manage.py makemigrations --check --dry-run` under CI-like env | **PASS** | `System check identified no issues` and `No changes detected`. |
| CI-04 | Full backend suite under CI-like env | `python manage.py test --verbosity=1 --noinput` under CI-like env (`--noinput` only to avoid the local interactive test-DB prompt) | **FAIL (pre-existing issues)** | Ran 2778 tests in 1527.361s: 2763 passed, 13 failures, 1 error, 1 expected failure, 0 skipped. All 14 problem cases were triaged; none was caused by the environment-detection fix. Details and root causes in `docs/analysis/backend-ci-fix.md`. |
| CI-05 | Failure triage rerun of the 14 problem cases | Same labels with `-e LANGUAGE_CODE=en-us` | PASS (11) / FAIL (3) | 11 locale-sensitive cases pass, confirming `local_settings.py:36` default `LANGUAGE_CODE="id"` as their cause. Remaining: Swagger 401 (`horilla_api/urls.py:19-22` ties public schema to `DEBUG`), favicon scan of the local `staticfiles` volume (`hris_branding/tests/test_branding.py:134` skips `static`, not `staticfiles`), and a pre-existing missing `|escapejs` in two `hris_branding` templates. No additional fixes were applied because these are outside the CI-environment scope. |
| CI-06 | Lint / format / workflow validation | `ruff check`, `ruff format --check` with `backend/pyproject.toml`; `python -m compileall`; YAML parse of both workflows; `git diff --check` | **PASS** | All checks passed; 3 changed Python files formatted; both workflow YAML files parse; mobile workflow unchanged; no whitespace errors. |
| CI-07 | Remote Backend workflow after fix | `gh run list --repo galihagussaputra/hris-management` | PENDING | No push authorized. Original failing run: `46373906815`; remote status remains FAIL until the fix is pushed and a new run succeeds. |

## 8. Chronological additions — 2026-11-30 (residual failure forensic audit)

Appended, not replacing any earlier row. Full evidence: `docs/analysis/backend-ci-residual-failures.md`. Audit-only: no application, test, workflow, Compose, environment, database, or volume changes; no commit and no push.

| ID | Check | Command | Status | Notes |
|---|---|---|---|---|
| AUD-01 | Git safety / fix scope | `git status --short`; `git rev-parse HEAD origin/main`; `git cat-file -t 7daa62cc...`; `git diff 9aa554dd 7daa62cc --name-only` | CONFIRMED | HEAD `7daa62cc` (fix commit intact), origin `9aa554dd`; fix touched only 5 files, none of which is a failing test, template, API URL, locale setting, workflow, or Compose file. |
| AUD-02 | Clean CI-equivalent checkout | `git archive HEAD backend` → `/tmp/opencode/audit-ci-checkout`; settings probe from a temporary container copy | CONFIRMED | `local_settings.py` is Git-ignored (`backend/.gitignore:59`), absent from HEAD; `.env` is untracked. Clean checkout resolves `LANGUAGE_CODE=en-us`, `TIME_ZONE=Asia/Kolkata`, `DEBUG=False`. No `staticfiles` directory exists in a fresh checkout. |
| AUD-03 | A — localization reruns (11 cases) | `docker-compose exec ... web env -u LANGUAGE_CODE python manage.py test <11 labels> --noinput`; repeat with `-e LANGUAGE_CODE=en-us -e TIME_ZONE=Asia/Kolkata` | FAIL (local) / **PASS (CI-equivalent)** | Local default (`id` from ignored `local_settings.py:36`): 10 failures + 1 error in 5.852s. CI-equivalent base defaults: 11 OK in 8.922s. **Correction to CI-05:** these 11 failures do not reproduce on GitHub Actions. Ten are English-only test expectations; one (`test_sunday_company_leave_zeroes_minimum_hour`) exposes a real pre-existing locale defect (`attendance/methods/utils.py:470-471` compares `strftime("%A") == "Sunday"` with translated `WEEK_DAYS[6] == "Minggu"`). |
| AUD-04 | B — Swagger schema access | Same test with `DEBUG=1`; repeat from clean `HEAD` copy with `DEBUG=0` | PASS (`DEBUG=1`) / **FAIL (`DEBUG=0`)** | `DEBUG=1`: 1 test OK in 0.860s. Clean HEAD + `DEBUG=0`: 401 != 200, FAIL in 0.027s. `horilla_api/urls.py:19-22` intentionally uses `IsAdminUser` when `DEBUG=False` (documented at `docs/api/current-api-inventory.md:117`); the workflow sets `DEBUG=0`, so CI reproduces. Pre-existing; do not relax permissions — fix the test to authenticate and add an anonymous-401 assertion. |
| AUD-05 | C — favicon/staticfiles scan | Read-only scan of `git archive HEAD` checkout with `hris_branding/tests/test_branding.py:127-140` logic; MD5 compare in container | **PASS (clean)** / FAIL (local) | Clean checkout: 2159 HTML files checked, 0 offenders. Local failure comes from 4 Ionicons dev-server HTML files copied by `collectstatic` (`backend/docker/entrypoint.sh:86`) into the named `staticfiles` volume (`docker-compose.yml:24,54,115`); source/volume `connector.html` MD5 both `2be0e98a93bb1d6866527b04a89019a5`. Test skips `static` but not `staticfiles` (`test_branding.py:134`). Local-only artifact; no volume changed. |
| AUD-06 | D — escapejs scan | Import `problems_in()`/`templates()` read-only; repeat over clean `HEAD` checkout; `escapejs()` semantics probe | **FAIL (both)** | Exactly two offenders in tracked templates: `hris_branding/templates/admin/hris_branding/brandingprofile/preview.html:21` and `hris_branding/templates/hris_branding/branding_settings.html:48`. Clean checkout reproduces → CI reproduces. `escapejs("L'utilisateur")` → `L\\u0027utilisateur`; no current catalog entry for the msgid, so the defect is latent (broken confirm dialog in apostrophe-using locales; conditional XSS). Pre-existing source defect. |
| AUD-07 | Root-cause classification | Source reads + history of all relevant files | CONFIRMED | All 14 cases pre-date the CI fix; none introduced by it. 10 = local config/test expectation; 1 = real locale logic defect; 1 = intentional Swagger boundary vs dev-only test; 1 = local volume artifact; 1 = genuine template security defect. |
| AUD-08 | Audit documentation and Git verification | `git status --short`; `git diff --stat`; `git diff --check` | PASS | Only `docs/analysis/backend-ci-residual-failures.md` (new) and this §8 were added by the audit; pre-existing uncommitted docs preserved; no commit and no push. |

## 9. Chronological additions — 2026-12-01 (residual backend remediation)

Appended, not replacing any earlier row. Full evidence: `docs/analysis/backend-ci-residual-remediation.md`. Three independent commits were made on top of the unchanged CI fix `7daa62cc`; no push.

| ID | Check | Command | Status | Notes |
|---|---|---|---|---|
| REM-01 | Work Item A — baseline defect | `HORILLA_ENV=test DEBUG=0 LANGUAGE_CODE=id` vs. `en-us`, `python manage.py test attendance.tests.test_company_leave_and_range.TestCompanyLeaveAndRange.test_sunday_company_leave_zeroes_minimum_hour --noinput` | FAIL (`id`) / PASS (`en-us`) | `AssertionError: '08:00' != '00:00'` under Indonesian; English hides the real locale defect. Confirms `strftime("%A")` vs. translated `WEEK_DAYS[6]` root cause. |
| REM-02 | Work Item A — fix and regression tests | `python manage.py test attendance.tests.test_company_leave_and_range attendance.tests.test_day_checking --verbosity=1 --noinput` | **PASS** | `/tmp/opencode/remediation-a-tests-final.log`: `Ran 12 tests in 0.949s`, `OK`. Numeric `weekday()` comparison; tests cover Sunday/non-Sunday under `id` and `en`, plus week-scoped Sunday under `id`. Commit `876c56c8`. |
| REM-03 | Work Item B — template escaping | `python manage.py test horilla.tests.test_translations_escaped_in_js hris_branding.tests.test_branding --verbosity=2 --noinput`; narrower escaping + branding-profile rerun | **PASS** (escaping) / local FAIL (favicon) | Added `|escapejs` to both branding confirmations. `/tmp/opencode/remediation-b-tests.log:367` shows the new hostile-translation output test `ok`; only failure is the known local `staticfiles` favicon artifact. Narrower rerun: 10 tests OK. Commit `e7891ac4`. |
| REM-04 | Work Item C — schema boundary | `python manage.py test horilla_api.tests.test_api_versioning --verbosity=1 --noinput` with `DEBUG=0`, then `DEBUG=1` | **PASS (both)** | `/tmp/opencode/remediation-c-tests-debug0-final.log`: 4 tests OK in 3.008s. `/tmp/opencode/remediation-c-tests-debug1-final.log`: 4 tests OK in 3.039s. Anonymous denied, non-admin `403`, admin `200`; `horilla_api/urls.py` untouched. Commit `659c6da4`. |
| REM-05 | Lint / format / compile / diff | `ruff check`, `ruff format --check` with `backend/pyproject.toml`; `python -m compileall -q`; `git diff --check` / `git diff --cached --check` | **PASS** | All changed Python files clean; two files formatted before the final recheck; no whitespace errors. Ruff installed outside the repo. |
| REM-06 | Full backend suite after all three commits | `docker-compose exec -T -e HORILLA_ENV=test -e DEBUG=0 -e SECRET_KEY=<ci-test-key> -e ALLOWED_HOSTS='*' -e DB_INIT_PASSWORD=<documented-default> -e LANGUAGE_CODE=en-us -e TIME_ZONE=Asia/Kolkata web python manage.py test --verbosity=1 --noinput` | **FAIL (exit 1; local-only cause)** | `/tmp/opencode/remediation-full-test.log`: `Ran 2784 tests in 1676.407s`; 2782 passed, 1 failed, 0 errors, 0 skipped, 1 expected failure. Sole failure: local `staticfiles` favicon scan (`BrandingTemplateNormalizationTests.test_no_upstream_template_owns_favicon_markup`), already proven absent in a clean checkout. Locale env emulates clean-checkout defaults; no new failure from the remediations. |
| REM-07 | Git provenance and preservation | `git log --oneline -8`; `git show --stat --name-only` per commit; `git status --short` | **PASS** | Commits `876c56c8`, `e7891ac4`, `659c6da4` contain only their authorized files. CI fix `7daa62cc` intact. Pre-existing uncommitted docs and newly appeared mobile files preserved and unstaged. No reset/amend/rebase/force-push/push. |
| REM-08 | Final status | Evidence above + remote run check | **CONDITIONAL PASS** | Three authorized fixes verified; local full suite still exits 1 for a known environment artifact; no successful new GitHub Actions run exists (latest known backend run `46373906815` FAIL). Do not report remote PASS without an authorized push and successful run. |
