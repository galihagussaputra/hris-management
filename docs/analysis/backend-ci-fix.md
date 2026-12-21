# Backend GitHub Actions CI Fix — Evidence Report

Status: implementation and local verification in progress. This is the only workstream touched by this task: no Phase 3A models/APIs, no rebranding, no migration-history change, and no mobile workflow change. Historic evidence in `docs/testing/test-results.md` is preserved; new results are appended chronologically in §7 of that file.

## 1. Original failure and workflow run ID

| Item | Value |
|---|---|
| Workflow | `Backend quality gates` (`.github/workflows/backend.yml`) |
| Failed run | `46373906815` (commit `9aa554ddacc37d1743ea6638b6ad9e1bc64232f4`) |
| Earlier matching failure | `46373388387` (commit `bf416ffb`) |
| Mobile workflow | PASSED (`46373906819`), untouched by this fix |
| Failing step | `System check` → `python manage.py check` (`.github/workflows/backend.yml:44-45`) |
| Original error | `django.core.exceptions.ImproperlyConfigured: Horilla production security check failed:` with `ALLOWED_HOSTS must be set ...` and `DB_INIT_PASSWORD must be changed ...` |

GitHub authentication/push (F-11) was already working; this task concerns workflow execution only.

## 2. Confirmed root cause (source references)

The initial hypothesis is confirmed, with one important detail: **the failure was reproduced exactly**, and local development had masked it.

1. `.github/workflows/backend.yml:26-31` supplies `HORILLA_ENV: test` and `DEBUG: "0"` but no `ALLOWED_HOSTS` or `DB_INIT_PASSWORD`.
2. Original `backend/horilla/settings/security.py:28-29` was:
   `return (not debug) or (horilla_env or "").strip().lower() == "production"`.
   Because it is an **OR**, `DEBUG=False` alone made the result `True`; `HORILLA_ENV=test` never entered the decision.
3. Original `backend/horilla/settings/base.py:678-681` assigned `IS_PRODUCTION = is_production_mode(DEBUG, HORILLA_ENV)` and called `validate_production_secrets(SECRET_KEY, ALLOWED_HOSTS, DB_INIT_PASSWORD)`.
4. With no CI `.env`, `backend/horilla/settings/base.py:30` falls back to `ALLOWED_HOSTS=["*"]` and `:493-494` falls back to the documented DB init password. Both are rejected by `security.py:51-67`, so the module import failed before any test ran.
5. Settings loading order was checked: `backend/horilla/settings/__init__.py:6-13` imports `base`, then `addons`, then `local_settings`; `addons.py:8-32` and `local_settings.py:14-26` do not reinterpret `HORILLA_ENV` or the production gates. `backend/horilla/settings/base.py:422` did interpret it separately for Sentry (`HORILLA_ENV or (...)`), which was an inconsistent second reading of the same variable.
6. Local development did not show the failure because `docker-compose.yml:8-19` injects `.env` values for `ALLOWED_HOSTS` and `DB_INIT_PASSWORD`; a diagnostic import with `HORILLA_ENV=test DEBUG=0` inside the running container showed `IS_PRODUCTION=True` but valid host/password values, so validation passed silently. With CI-like values (wildcard hosts + documented default password) the same container reproduced the exact `ImproperlyConfigured` traceback.

Confirmed classification: **inconsistent environment detection** — `DEBUG` was treated as an authoritative production signal and `HORILLA_ENV=test` was ignored. Not a missing CI secret; adding production secrets to CI would have masked the defect and weakened the separation.

## 3. Exact files changed

| File | Change |
|---|---|
| `backend/horilla/settings/security.py` | Added explicit mode constants and `resolve_environment()`; `is_production_mode()` now delegates to it; updated module docstring. Validation functions themselves are unchanged. |
| `backend/horilla/settings/base.py` | Imports security helpers once at module top; computes `ENVIRONMENT` from `HORILLA_ENV` with `DEBUG` as fallback; uses `ENVIRONMENT` for Sentry; `IS_PRODUCTION = ENVIRONMENT == PRODUCTION`; production gate blocks unchanged. |
| `backend/horilla/tests/test_settings_environment.py` | New: 16 environment/settings regression tests using isolated subprocess imports with `.env` reads disabled. |
| `docs/analysis/backend-ci-fix.md` | This report. |
| `docs/testing/test-results.md` | Chronological CI-fix rows appended in §7; historical rows untouched. |

Not changed: `.github/workflows/backend.yml`, mobile workflow, Compose files, `.env`/`.env.example`, migration files, application models/APIs, rebranding identifiers, legal/provenance files.

## 4. Explanation of the fix

`HORILLA_ENV` is now the single authoritative environment mode; `DEBUG` is consulted only when the mode is absent. `test` and `production` are authoritative regardless of `DEBUG`. An unset mode, `development` with `DEBUG=False`, and unrecognised values all resolve to `production` so nobody can turn off the gates by flipping `DEBUG`. `base.py` computes `ENVIRONMENT` once and uses it for both Sentry tagging and the security gates, removing the second, inconsistent interpretation.

Production validation itself was **not** relaxed: `validate_production_secrets()` and `apply_secure_defaults()` still run for every production-mode import, with identical rules.

## 5. Environment behavior before and after

| `HORILLA_ENV` | `DEBUG` | Before | After |
|---|---|---|---|
| `test` | `0` | production → CI rejected | **test → accepted** |
| `test` | `1` | test | test |
| `development` | `1` | development | development |
| `development` | `0` | production | production (fails closed) |
| `production` | `0` or `1` | production | production |
| unset | `1` | development | development |
| unset | `0` | production | production |
| `staging` / typo | `0` | production | production |
| `staging` / typo | `1` | development | production (fails closed) |

## 6. Regression test cases and results

Command (CI-like environment, local Compose stack):

```bash
COMPOSE=/usr/libexec/docker/cli-plugins/docker-compose
$COMPOSE -p hris-management exec -T \
  -e HORILLA_ENV=test -e DEBUG=0 \
  -e SECRET_KEY=ci-only-not-a-production-secret \
  -e ALLOWED_HOSTS='*' -e DB_INIT_PASSWORD=<documented-insecure-default> \
  web python manage.py test horilla.tests.test_settings_environment --verbosity=2 --noinput
```

Result: **16 tests, OK** (console output captured during this task; no separate log file was retained for this short run).

| Scenario | Test | Result |
|---|---|---|
| `test` + `DEBUG=0` | `SettingsLoadingTests.test_ci_test_mode_with_debug_false` | PASS |
| `test` + `DEBUG=1` | `SettingsLoadingTests.test_test_mode_with_debug_true` | PASS |
| Development preserved | `SettingsLoadingTests.test_development_mode_keeps_existing_behavior` | PASS |
| Production valid | `SettingsLoadingTests.test_production_mode_with_valid_configuration_is_accepted` | PASS |
| Production wildcard `ALLOWED_HOSTS` | `SettingsLoadingTests.test_production_rejects_wildcard_allowed_hosts` | PASS (rejected) |
| Production default/insecure DB init password | `SettingsLoadingTests.test_production_rejects_documented_db_init_password` | PASS (rejected) |
| Production missing required security config | `SettingsLoadingTests.test_production_rejects_missing_secret_key` | PASS (rejected) |
| Unset mode + `DEBUG=0` fails closed | `SettingsLoadingTests.test_unset_mode_with_debug_false_fails_closed` | PASS |
| Unknown mode fails closed | `SettingsLoadingTests.test_unknown_mode_fails_closed`, `EnvironmentResolutionTests.test_unknown_mode_fails_closed_instead_of_disabling_gates` | PASS |
| Mode parsing/case | `EnvironmentResolutionTests.test_mode_is_trimmed_and_case_folded` | PASS |
| `production` + `DEBUG=1` | `EnvironmentResolutionTests.test_production_mode_is_authoritative_even_with_debug_true` | PASS |
| Env not mutated for later tests | `EnvironmentResolutionTests.test_resolving_modes_does_not_touch_process_environment`, `SettingsLoadingTests.test_subprocess_results_do_not_mutate_parent_environment`, both `tearDown()` snapshots | PASS |

Settings are imported in a subprocess with `environ.Env.read_env` patched to a no-op, so no developer `.env` can influence the assertions and no controlled environment variable leaks from the parent process.

The 16 tests were rerun after the full-suite triage with the same command: **16 tests, OK in 6.202s** (first run 6.959s).

## 7. Backend test results

Full suite under the CI-like environment (`HORILLA_ENV=test`, `DEBUG=0`, CI test key, wildcard hosts, documented default DB password; `--noinput` only to avoid the local interactive test-DB prompt):

```text
Ran 2778 tests in 1527.361s
FAILED (failures=13, errors=1, expected failures=1)
```

| Outcome | Count |
|---|---:|
| Total | 2778 |
| Passed | 2763 |
| Failed | 13 |
| Errors | 1 |
| Expected failures | 1 |
| Skipped | 0 |

The single expected failure is `payroll.tests.test_contract_period_edge_cases...test_pay_stops_when_the_notice_period_ends_mid_period`, documented in that module as a known payroll gap.

### 7.1 Triage of the 14 problem cases

The same 14 test labels were rerun with `-e LANGUAGE_CODE=en-us`: **14 tests, 11 passed, 3 failed** (`Ran 14 tests in 58.091s`). This isolates the causes:

| Cases | Root cause | From CI fix? | Evidence |
|---|---|---|---|
| 11 locale-sensitive cases (quick-date `Today` KeyError, 3 attendance/popover cases, overtime/payroll label and `Yes/No` assertions) | `backend/horilla/settings/local_settings.py:36` defaults `LANGUAGE_CODE="id"`; tests assert English strings. GitHub Actions sets no `LANGUAGE_CODE`, so the same default would apply there. | **No** — settings environment detection only; localization default is unchanged. | All 11 pass with `LANGUAGE_CODE=en-us`; fail with the default `id`. |
| `ApiSchemaTests.test_schema_is_generated_declares_v1_and_describes_the_api` (401) | `backend/horilla_api/urls.py:19-22` sets `public=settings.DEBUG` and `IsAdminUser` when `DEBUG=False`; the workflow deliberately sets `DEBUG=0`. | **No** — pre-existing coupling of schema access to `DEBUG`. | Rerun still 401 with `DEBUG=0`; passes in local dev with `DEBUG=1`. |
| `BrandingTemplateNormalizationTests.test_no_upstream_template_owns_favicon_markup` | Local-only artifact: the Docker `staticfiles` volume contains collected Ionicons dev-server HTML; `hris_branding/tests/test_branding.py:134` skips paths containing `static` but not `staticfiles`. A fresh GitHub runner has no such volume. | **No** — local volume, not repository source or settings. | Offenders listed under `/app/staticfiles/build/vendor/ionicons/...`; no offender under `/app` source templates. |
| `TranslationsAreEscapedInJavaScript.test_no_template_puts_an_unescaped_translation_inside_a_js_string` | Genuine pre-existing source defect: `hris_branding/templates/admin/hris_branding/brandingprofile/preview.html:21` and `hris_branding/templates/hris_branding/branding_settings.html:48` use `{% trans %}` inside a JS string without `|escapejs`; asserted at `horilla/tests/test_translations_escaped_in_js.py:241-257`. | **No** — those templates were not touched by this fix. | Rerun still fails with identical two paths. |

No additional code changes were made for these four groups: they are pre-existing product/test or local-runtime issues, outside the authorized CI environment fix. They need separate decisions/workstreams; in particular the branding template fix must not be mixed into the rebranding audit workstream without explicit approval.

## 8. Lint / format results

| Check | Command | Result |
|---|---|---|
| Configured lint (`ruff check`, project `backend/pyproject.toml` rules) | `ruff check --config backend/pyproject.toml backend/horilla/settings/base.py backend/horilla/settings/security.py backend/horilla/tests/test_settings_environment.py` | PASS — All checks passed |
| Format check | `ruff format --check --config backend/pyproject.toml ...` | PASS — 3 files already formatted (one reformat applied to the new test file before final check) |
| Byte compilation | `python -m compileall -q` on the three changed Python files | PASS |
| Workflow YAML | `python3` `yaml.safe_load` on both workflow files | PASS — backend/mobile parse cleanly |
| Mobile workflow untouched | `git status --short .github/workflows/` + `git diff -- .github/workflows/` | PASS — no output |
| Whitespace | `git diff --check` | PASS — no output |

Local tooling note: `ruff` is not installed in the repository image; it was installed into `/tmp/opencode/ruff-tool` for this check only, with no repository dependency change.

## 9. Git commit hash and message

- Commit: `7daa62cc1632a01a78d01d6191efde98b87e3476` (`7daa62cc`)
- Message: `fix(ci): correct backend test environment detection`
- Files in commit: `backend/horilla/settings/base.py`, `backend/horilla/settings/security.py`, `backend/horilla/tests/test_settings_environment.py`, `docs/analysis/backend-ci-fix.md`, `docs/testing/test-results.md` (§7 rows only).
- The pre-existing uncommitted Phase 2 rows (§6 of `docs/testing/test-results.md`) and the three unrelated analysis documents under `docs/analysis/` were preserved and excluded from this commit.
- This hash line was filled in after the commit was created; it is intentionally left uncommitted so no amend or second commit is needed.

## 10. Remaining limitations or risks

- The full backend suite is **not green**: 13 failures + 1 error remain, triaged in §7.1 as pre-existing/local issues unrelated to the environment fix. In particular, 11 locale failures would also occur in GitHub Actions because `local_settings.py:36` defaults to `LANGUAGE_CODE="id"`, and the Swagger/escapejs failures are genuine repository issues. The original workflow failure (settings check) is fixed, but the workflow cannot be called green until those are separately resolved.
- Remote Backend workflow verification is pending; local success is not CI success.
- Local full-suite run uses `--noinput` to avoid an interactive test-database prompt; GitHub Actions runs without that flag in a fresh runner.
- CI supplies a test-only `SECRET_KEY`; production must still provide real secrets and real hosts (unchanged gates).
- `HORILLA_ENV=development` with `DEBUG=0` now deliberately fails closed; deployments that used that combination must set `HORILLA_ENV=production` (as `docker-compose.prod.yml:18` already does).
- Known upstream warnings (`RuntimeWarning` during app initialization) remain recorded, not suppressed.
- No push is performed without explicit authorization.

## 11. Latest GitHub Actions Backend workflow run ID and result

Original failing run: `46373906815` (Backend quality gates, commit `9aa554dd`). No push has been authorized for this fix, so no new run exists yet. Remote status remains **FAIL / unverified**; final PASS requires a successful new Backend workflow run.
