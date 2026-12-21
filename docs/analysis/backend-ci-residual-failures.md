# Residual Backend Test Failures — Forensic Audit (2026-11-30)

## 1. Executive summary

The full backend suite after commit `7daa62cc1632a01a78d01d6191efde98b87e3476` (`fix(ci): correct backend test environment detection`) reported **2778 tests: 2763 passed, 13 failed, 1 error, 1 expected failure, 0 skipped**. The 14 problem cases were audited individually. None was introduced by the CI fix: `git diff 9aa554dd 7daa62cc --name-only` contains only `backend/horilla/settings/base.py`, `backend/horilla/settings/security.py`, `backend/horilla/tests/test_settings_environment.py`, `docs/analysis/backend-ci-fix.md`, and `docs/testing/test-results.md`.

One earlier conclusion is **corrected by this audit**: the 11 "localization" failures are **not reproducible in a clean GitHub Actions checkout**. `backend/horilla/settings/local_settings.py` (which sets `LANGUAGE_CODE="id"`) is Git-ignored (`backend/.gitignore:59`), absent from `HEAD`, and absent from `git archive HEAD`. A clean checkout falls back to `base.py:381-382` (`en-us`, `Asia/Kolkata`), and all 11 tests pass under those values. The failures are specific to this developer container, where both the ignored file and `.env:15` set Indonesian. However, one of the 11 cases also exposes a **genuine pre-existing functional defect**: `attendance/methods/utils.py:470-471` compares an English `strftime("%A")` weekday against a translated `WEEK_DAYS` label; under Indonesian, Sunday company leave is silently ignored. Forcing `LANGUAGE_CODE=en-us` in tests would mask that defect.

The remaining three categories are: a pre-existing Swagger test/security-boundary mismatch that **does** reproduce in CI (`DEBUG=0` → `IsAdminUser` → 401), a **local-only** `staticfiles` volume artifact that does **not** reproduce in CI, and a **genuine pre-existing** missing-`|escapejs` defect in two tracked branding templates that **does** reproduce in CI.

Final classification: **pre-existing test/config mismatches (11 locale cases, Swagger), one pre-existing functional locale defect, one local-only artifact, one pre-existing template security defect — none introduced by the CI fix.** No remediation was implemented; this is an audit-only workstream.

## 2. Audit scope

Categories A–D only, as authorized:

- **A. Localization failures** — tests, `local_settings.py`, test configuration, workflow environment, and whether `LANGUAGE_CODE=en-us` is a valid test configuration or masks a functional defect.
- **B. Swagger/OpenAPI 401** — `horilla_api/urls.py`, `DEBUG=0` behavior, `IsAdminUser`, relevant tests and documented intent; no permission relaxation.
- **C. Favicon/staticfiles scan** — exact assertion, volume origin, `static` vs `staticfiles`, clean-environment reproducibility; no volume deletion or test-only blanket ignore.
- **D. Escapejs template failures** — exact paths/lines, test assertions, `escapejs` semantics, security impact; no template changes.

Out of scope and untouched: Phase 3A organization work, rebranding, API/schema changes, Compose, workflow, `.env`, migrations, mobile, dependencies, and any implementation of the recommended fixes.

## 3. Git state before and after audit

**Before** (captured at start, no changes made):

```text
branch          : main
HEAD            : 7daa62cc1632a01a78d01d6191efde98b87e3476
origin/main     : 9aa554ddacc37d1743ea6638b6ad9e1bc64232f4
git cat-file -t : commit
subject         : fix(ci): correct backend test environment detection
```

Pre-existing uncommitted work, preserved verbatim:

```text
 M docs/analysis/backend-ci-fix.md          # commit hash filled in after the commit
 M docs/testing/test-results.md             # Phase 2 §6 and CI §7 rows
?? docs/analysis/phase-2-final-verification.md
?? docs/analysis/phase-3a-organization-design.md
?? docs/analysis/rebranding-audit.md
```

**After** (see the final Git verification in the audit response): same `HEAD`, same `origin/main`, same fix commit object and message. This audit adds only `docs/analysis/backend-ci-residual-failures.md` (new) and appends §8 to `docs/testing/test-results.md`. Nothing was committed or pushed.

## 4. Detailed findings

### A. Localization failures (11 cases: 10 failures + 1 error)

**Exact failing tests** (all from `/tmp/opencode/backend-ci-fix-full-test.log:5763-5801,5819-5906`):

| # | Test | Assertion line |
|---|---|---|
| 1 | `horilla_views.tests.test_quick_date_filters.QuickDateFilterTests.test_single_days_are_unchanged` (ERROR) | `test_quick_date_filters.py:96` |
| 2 | `attendance.tests.test_company_leave_and_range.TestCompanyLeaveAndRange.test_sunday_company_leave_zeroes_minimum_hour` | `test_company_leave_and_range.py:26` |
| 3 | `attendance.tests.test_half_day_resolution.DayHoursSaveTests.test_the_absent_popover_lists_short_hours_days_with_what_was_worked` | `test_half_day_resolution.py:775` |
| 4 | `attendance.tests.test_half_day_resolution.HalfDayLeaveNaturalTests.test_absent_popover_lists_the_half_absent_day` | `test_half_day_resolution.py:449` |
| 5 | `payroll.tests.test_overtime_slab_payslip.SlabPayslipTests.test_the_popover_lists_the_days` | `test_overtime_slab_payslip.py:202` |
| 6 | `payroll.tests.test_pay_adjustments.BulkFormTests.test_taxable_and_pre_tax_are_separate_inputs` | `test_pay_adjustments.py:537` |
| 7 | `payroll.tests.test_pay_adjustments.ViewTests.test_the_actions_menu_offers_delete_through_the_shared_dialogs` | `test_pay_adjustments.py:1078` |
| 8 | `payroll.tests.test_pay_adjustments.ViewTests.test_the_tax_setting_is_just_yes_or_no_and_relabels_with_the_type` | `test_pay_adjustments.py:1356` |
| 9 | `payroll.tests.test_salary_structure_detail.CalculationSummaryTests.test_a_flat_amount_reports_the_basis_it_actually_uses` | `test_salary_structure_detail.py:121` |
| 10 | `payroll.tests.test_salary_structure_detail.ComponentRowsTests.test_each_row_carries_what_the_table_shows` | `test_salary_structure_detail.py:187` |
| 11 | `payroll.tests.test_salary_structure_detail.ComponentRowsTests.test_in_ctc_is_derived_from_what_the_component_is` | `test_salary_structure_detail.py:249` |

**Original failure output** (representative excerpts, full text in the log):

```text
KeyError: 'Today'                                            # line 5769
AssertionError: '08:00' != '00:00'                           # line 5777
Couldn't find 'Wed, 02 Sep 2026' ... <span ...>Rab, 02 Sep 2026</span>   # lines 5790-5800
AssertionError: 'Wed, 02 Sep' not found in ... Rab, 02 Sep  # lines 5823-5824
[('true', 'Ya'), ('false', 'Tidak')] != [('true', 'Yes'), ('false', 'No')]  # lines 5832,5859
Regex didn't match: '>\s*Delete\s*<' ...                     # line 5850
AssertionError: 'Tidak' != 'No' / 'Ya' != 'Yes'              # lines 5879,5890,5902
```

**Configuration evidence.** `backend/horilla/settings/local_settings.py:33-37` sets `LANGUAGE_CODE = os.environ.get("LANGUAGE_CODE", "id")` and `TIME_ZONE = ... "Asia/Jakarta"`; `.env:14-15` sets the same values. But `backend/.gitignore:59` ignores `local_settings.py`, `git ls-files --stage backend/horilla/settings/local_settings.py` is empty, `git cat-file -e HEAD:...local_settings.py` fails, and `git archive HEAD backend` contains neither that file nor `backend/staticfiles`. `.github/workflows/backend.yml:26-31` sets `DATABASE_URL`, `REDIS_URL`, `SECRET_KEY`, `HORILLA_ENV=test`, `DEBUG=0` — **no `LANGUAGE_CODE` or `TIME_ZONE`** — and runs `python manage.py test --verbosity=1` at line 49.

**Reproduction.**

1. `docker-compose exec -e HORILLA_ENV=test -e DEBUG=0 -e ... web env -u LANGUAGE_CODE python manage.py test <11 labels> --noinput`: **10 failures + 1 error in 5.852s** (`/tmp/opencode/audit-locale-id.log`). Removing the `.env` value does not help because the ignored local file still defaults to `id`.
2. Same with `-e LANGUAGE_CODE=en-us -e TIME_ZONE=Asia/Kolkata` (the values a clean `HEAD` checkout derives from `base.py:381-382`): **11 tests OK in 8.922s** (`/tmp/opencode/audit-locale-ci.log`). An earlier triage with only `LANGUAGE_CODE=en-us` also passed all 11.
3. Direct settings check from a `git archive HEAD` copy mounted at `/tmp/audit-ci-backend` inside the container, with `TIME_ZONE` unset: `local_settings_present= False`, `settings.DEBUG= False`, `LANGUAGE_CODE= en-us`, `TIME_ZONE= Asia/Kolkata`.

**Root cause — two distinct issues.**

- **10 cases: test-expectation / local-configuration mismatch.** Tests hard-code English strings while the app correctly localizes them. Read-only translation check under `LANGUAGE_CODE=id`: `Today -> Hari ini`, `Delete -> Hapus`, `Wednesday -> Rabu`, `Yes -> Ya`, `No -> Tidak`. The production code behaves as configured; the tests are not locale-independent.
- **1 case (#2): genuine pre-existing functional defect.** `backend/attendance/methods/utils.py:470-471` computes `attendance_day = attendance_datetime.strftime("%A")` (Python/OS locale → `"Sunday"`), while `backend/base/models.py:37-45` defines `WEEK_DAYS` with `_("Sunday")`. Under `LANGUAGE_CODE=id` the comparison at `utils.py:513-521` is `"Sunday" != "Minggu"`, so a configured Sunday company leave is ignored and `08:00` is returned instead of `00:00`. Verified read-only: `strftime_A=Sunday`, `WEEK_DAYS[6]=Minggu`, `LANGUAGE_CODE=id`. Setting `LANGUAGE_CODE=en-us` in the test environment would **mask** this legitimate behavior.

**Clean CI-like reproduction:** **No** for all 11 as observed locally — a clean checkout has no `local_settings.py`, so `en-us` applies and all 11 pass. **But** the weekday comparison defect is real for any Indonesian deployment and is only hidden, not fixed, by English tests.

**Classification:** local-environment-specific (10) and pre-existing functional defect (1); **not introduced by the CI fix** (diff scope above). The earlier statement in `docs/analysis/backend-ci-fix.md` §7.1 / `docs/testing/test-results.md` CI-05 that these failures "would also occur in GitHub Actions" is **not supported** by this audit.

**Risk:** CI risk low (clean checkout passes). Deployment risk moderate: under `LANGUAGE_CODE=id`, Sunday company leave is silently not applied. Remediation must fix the weekday comparison, not merely set an English test locale.

### B. Swagger / OpenAPI 401 (1 failure)

**Test and assertion:** `backend/horilla_api/tests/test_api_versioning.py:32-45`; `self.assertEqual(response.status_code, 200)` at line 37 for an anonymous `GET /api/v1/swagger.json/`.

**Source and documented intent:** `backend/horilla_api/urls.py:19-22` — `public=settings.DEBUG` and `permission_classes=(AllowAny,) if settings.DEBUG else (IsAdminUser,)`. `docs/api/current-api-inventory.md:117` records: "Schema is public only when `DEBUG=True`; otherwise `IsAdminUser`". The workflow sets `DEBUG=0` (`.github/workflows/backend.yml:31`).

**Original output:** `AssertionError: 401 != 200` (`/tmp/opencode/backend-ci-fix-full-test.log:5803-5808`).

**Reproduction:**

1. `HORILLA_ENV=test DEBUG=1`, same test: **1 test OK in 0.860s** (`/tmp/opencode/audit-swagger-debug1.log`) — the test assumes development-only schema access.
2. Clean `git archive HEAD` checkout at `/tmp/audit-ci-backend`, `HORILLA_ENV=test DEBUG=0`, `LANGUAGE_CODE=en-us`, `TIME_ZONE=Asia/Kolkata`: **1 test FAIL in 0.027s** (`/tmp/opencode/audit-swagger-ci.log`), the same 401.
3. Settings probe: `DEBUG=0 → settings.DEBUG=False`; `DEBUG=1 → settings.DEBUG=True` under `HORILLA_ENV=test`.

**Clean CI-like reproduction:** **Yes** (workflow `DEBUG=0`, no `.env`, no `local_settings.py` needed). **Classification:** pre-existing (all involved files last touched in `f4662d10`, and none appears in the CI-fix diff); a test/permission-expectation mismatch, **not** a defect to be "fixed" by relaxing access.

**Risk:** medium if misremediated. Making the schema public whenever `DEBUG=False` would expose the full API surface in production. The current behavior is a deliberate security boundary; the test, not the permission, is wrong for a `DEBUG=0` run.

**Recommended separate remediation:** authenticate as a staff/superuser in this test (assert 200 and version `v1`), and add a companion negative test asserting 401 for anonymous access when `DEBUG=False`. Do not change `urls.py` permissions.

### C. Favicon / `staticfiles` scan (1 failure)

**Test and assertion:** `backend/hris_branding/tests/test_branding.py:126-140`; the scan at line 133 uses `backend.rglob("*.html")` where `backend = Path(__file__).resolve().parents[2]` (line 128), skips paths whose `parts` contain `"hris_branding"` **or `"static"`** (line 134), and asserts the shared include at line 138. It never skips `"staticfiles"`.

**Original output:** `AssertionError: '{% include "hris_branding/branding_head.html" %}' not found in '<!doctype html>...<title>Stencil Dev Server Connector 2.22.3 ...'` (`/tmp/opencode/backend-ci-fix-full-test.log:5811-5816`).

**Origin of the artifacts (read-only evidence):**

- Tracked source: `backend/static/build/vendor/ionicons/@stencil/core/dev-server/connector.html` (Git blob `8194e0c4738f2914d75850c5332190a9a5683f7c`), plus `templates/initial-load.html`, `templates/directory-index.html`, and `screenshot/compare/index.html`.
- `backend/docker/entrypoint.sh:86` runs `python manage.py collectstatic --noinput --clear`; `docker-compose.yml:24,54,115` mount the named `staticfiles` volume for `web`, `scheduler`, and nginx (`:107`). `Dockerfile:146` documents this boot behavior.
- Identical MD5 for source and volume copy: `2be0e98a93bb1d6866527b04a89019a5` for `connector.html` in both `/app/static/...` and `/app/staticfiles/...`. Four offending HTML files were listed under `/app/staticfiles/build/vendor/ionicons/...`; none under tracked application templates.
- `static` (source assets, skipped by the test) and `staticfiles` (collected output volume, **not** skipped) are different path components. By contrast, the escapejs test's `SKIP_DIRS` at `backend/horilla/tests/test_translations_escaped_in_js.py:52-60` explicitly includes `staticfiles`, which is why it did not report these files.

**Clean-environment reproduction:** a `git archive HEAD backend` checkout was scanned with the test's exact regex logic: **2159 HTML files checked, 0 offenders**. CI never runs `collectstatic` before `python manage.py test`, and `backend/staticfiles/` is Git-ignored (`.gitignore:27`, `backend/.gitignore:143`).

**Classification:** environment-specific local Docker volume artifact; **not** a production application defect and **not** reproducible in a clean CI-like checkout; not introduced by the CI fix. No volume was deleted or altered during the audit.

**Risk:** low — a false-failing local gate that can mislead triage. Remediation (separate task): teach the test to skip both `static` and `staticfiles` path components, or derive candidate templates from Django template loaders, after confirming the collected files are third-party vendor assets.

### D. Escapejs template failures (1 failure)

**Test and assertion:** `backend/horilla/tests/test_translations_escaped_in_js.py:241-257`; `self.assertEqual(problems, [], ...)` at line 252. The scanner (`problems_in`, lines 188-195) walks inline `<script>`/event-handler regions and flags `{% trans %}`/`{% blocktrans %}` inside JavaScript strings unless `|escapejs` is present (docstring lines 1-45).

**Exact offenders:**

- `backend/hris_branding/templates/admin/hris_branding/brandingprofile/preview.html:21`
  `onclick="return confirm('{% trans 'Reset all branding to defaults?' %}');"`
- `backend/hris_branding/templates/hris_branding/branding_settings.html:48`
  `onclick="return confirm('{% trans "Reset all branding to defaults?" %}');"`

**Original output:** two-item list at `/tmp/opencode/backend-ci-fix-full-test.log:5908-5913`, naming both paths and tags.

**Reproduction:**

1. Full suite: FAIL; 14-case triage rerun: FAIL (identical two items).
2. Read-only import of `problems_in()` and `templates()` in the live container: exactly the two offenders above.
3. Same read-only scan over the clean `git archive HEAD` checkout: identical two offenders → **CI reproduces**.
4. `escapejs` semantics (Django, read-only): `escapejs('Reset all branding to defaults?')` → `'Reset all branding to defaults?'`; `escapejs("L'utilisateur")` → `'L\\u0027utilisateur'`. The filter converts quotes/backslashes to `\uXXXX`, so the translation cannot terminate the JavaScript string early.
5. A grep of `backend/horilla/locale` and `backend/locale` found no translation entry for this msgid, so the current Indonesian/English rendering has no apostrophe: the bug is latent, not currently breaking the dialog.

**Root cause:** the two `onclick` handlers interpolate a translated string into a single-quoted JavaScript string without `|escapejs`. If a catalog supplies an apostrophe (e.g., French), the generated JS becomes `confirm('Réinitialiser l'...` → syntax error; the confirmation dialog and the reset action stop working. If translation content ever becomes tenant-controlled, the same gap is an XSS vector. This is a genuine source defect, **pre-existing** (last touched in `f4662d10`) and untouched by the CI fix.

**Classification:** pre-existing source/security defect; reproducible in clean CI; not environment-specific; not introduced by the fix.

**Risk:** medium latent (broken destructive-action confirmation in some locales; conditional XSS exposure). Remediation is a separate branding-template task: add `|escapejs` to both tags (or use the documented `{% filter escapejs %}` / `as t` capture pattern) and rely on the existing regression test. Do not mix it into the rebranding workstream without explicit approval.

## 5. Test evidence

| ID | Evidence | Result |
|---|---|---|
| E-01 | Full suite log `/tmp/opencode/backend-ci-fix-full-test.log:5763-5931` | 2778 tests; 13 failures + 1 error + 1 expected failure; 14 problem cases identified |
| E-02 | `git diff 9aa554dd 7daa62cc --name-only` | 5 files only; no failing test, template, API URL, locale setting, workflow, or Compose file changed |
| E-03 | Git object/history checks for the 11 locale tests, Swagger test/URLs, branding test/templates, escapejs test, workflow | All last touched in `f4662d10` (2026-11-30), before `7daa62cc`; `local_settings.py` has no history and is ignored |
| E-04 | `git archive HEAD backend` → `/tmp/opencode/audit-ci-checkout`, `/tmp/audit-ci-backend` | No `local_settings.py`, no `staticfiles`; settings probe `LANGUAGE_CODE=en-us`, `TIME_ZONE=Asia/Kolkata`, `DEBUG=False` |
| E-05 | Locale reruns `/tmp/opencode/audit-locale-id.log`, `/tmp/opencode/audit-locale-ci.log` | local default: 10 failures + 1 error (5.852s); CI-equivalent defaults: 11 OK (8.922s) |
| E-06 | Swagger reruns `/tmp/opencode/audit-swagger-debug1.log`, `/tmp/opencode/audit-swagger-ci.log` | `DEBUG=1`: OK (0.860s); clean HEAD + `DEBUG=0`: 401 FAIL (0.027s) |
| E-07 | Read-only scans in container and clean checkout | Favicon: 0/2159 offenders in clean checkout, 4 local `/app/staticfiles` offenders; escapejs: same 2 offenders in both |
| E-08 | Read-only translation/semantics probe | `Today -> Hari ini`, `Delete -> Hapus`, `Yes -> Ya`, `No -> Tidak`; `Sunday -> Minggu` vs `strftime("%A") -> Sunday`; `escapejs` escaping confirmed |
| E-09 | Existing triage log `/tmp/opencode/backend-ci-fix-rerun-enus.log` | 14 cases rerun with `LANGUAGE_CODE=en-us`: 11 pass, 3 fail (Swagger, favicon, escapejs) |

## 6. Reproduction results (summary)

| Category | Local dev container | Clean CI-like checkout | Reproduces in GitHub Actions? |
|---|---|---|---|
| A — locale expectations (10) | FAIL (`LANGUAGE_CODE=id`) | PASS (`en-us` from `base.py:381`) | **No** |
| A — Sunday company leave (1) | FAIL (real locale-dependent logic defect) | PASS in English tests; defect remains in code for `id` | No as a test failure; **yes as a latent Indonesian deployment defect** |
| B — Swagger 401 | FAIL with `DEBUG=0`; PASS with `DEBUG=1` | FAIL with `DEBUG=0` | **Yes** |
| C — favicon scan | FAIL from `staticfiles` volume | PASS (0 offenders) | **No** |
| D — escapejs | FAIL | FAIL (same 2 tracked templates) | **Yes** |

## 7. Root-cause classification

| Category | Origin | Introduced by `7daa62cc`? | Type | Severity |
|---|---|---|---|---|
| A (10) | Ignored local `local_settings.py` / `.env` Indonesian locale vs English-only test assertions | No | Local configuration + test-expectation mismatch | Low (CI) |
| A (1) | `attendance/methods/utils.py:470-471,513-521` comparing translated labels with an untranslated `strftime` name | No | Pre-existing functional locale defect | Moderate (deployment) |
| B | `horilla_api/urls.py:19-22` + test assuming `DEBUG=True`; documented intent at `current-api-inventory.md:117` | No | Pre-existing test/permission-expectation mismatch | Medium if misremediated |
| C | `collectstatic` output in named `staticfiles` volume; test skip list omits `staticfiles` | No | Local environment artifact | Low |
| D | Two tracked templates missing `|escapejs` | No | Pre-existing source/security defect | Medium latent |

## 8. Security and compatibility risks

- **Do not relax Swagger permissions.** `IsAdminUser` for `DEBUG=False` is an intentional boundary; changing it would expose the API schema publicly. Only the test's authentication assumption should change.
- **Do not "fix" locale tests by only setting `LANGUAGE_CODE=en-us` in CI and stopping.** That would hide the Sunday company-leave defect for Indonesian tenants; the weekday comparison needs its own fix.
- **Do not delete or prune the `staticfiles` volume** to make the favicon test pass. It is shared persistent runtime data; the test's skip logic is the correct remediation target.
- **Escapejs change is security-positive** but must be isolated from rebranding work so provenance/legal edits are not accidentally mixed in.
- **Compatibility:** the CI fix itself preserves production gates, development Compose behavior, migrations, models/APIs, mobile package identity, and workflows. This audit changes none of them.

## 9. Recommended remediation sequence (separate, explicitly approved tasks only)

1. **Swagger test alignment** — authenticate the schema test as staff/superuser and add an anonymous-401 test for `DEBUG=False`; leave `urls.py` permissions unchanged.
2. **Weekday comparison defect** — replace the translated-label comparison in `attendance/methods/utils.py` with a locale-independent weekday code (e.g., numerical `weekday()`), with a regression test under `LANGUAGE_CODE=id`.
3. **Escapejs template fix** — add `|escapejs` at the two `onclick` translations; the existing scanner test is the regression guard. Keep separate from rebranding.
4. **Locale-independent tests / test env** — after item 2, decide between `override_settings(LANGUAGE_CODE="en-us")` on the English-asserting tests or an explicit CI test variable; document that this is test configuration, not an application default change.
5. **Favicon scan scope** — skip both `static` and `staticfiles` (or use template loaders) in `hris_branding/tests/test_branding.py`, with evidence that collected vendor assets are third-party build output.
6. **Remote verification** — only after authorized push; PASS requires a successful new Backend quality gates run. Latest known run remains `46373906815` (FAIL).

This audit did **not** implement any of items 1–5.

## 10. Confirmation of no changes beyond documentation

- No application code, tests, GitHub Actions workflow, Docker Compose configuration, `.env` or environment default, database schema/migration, branding/template, Phase 3A model/API, mobile source, dependency, legal or provenance file was modified.
- No Docker volume, persistent data, or `staticfiles` content was deleted or altered. The only runtime artifacts created were read-only copies under `/tmp/opencode/audit-ci-checkout` and the container's `/tmp/audit-ci-backend`; the latter was removed after evidence collection. Test runs used the existing `test_hris_management` test database, created and destroyed by Django's test runner.
- The CI fix commit `7daa62cc1632a01a78d01d6191efde98b87e3476` was not amended, rebased, reset, squashed, or rewritten. No commit and no push were made for this audit.
- Only two documentation paths are touched by this audit: this new report and a new chronological §8 appended to `docs/testing/test-results.md`. Pre-existing uncommitted documentation listed in §3 remains present and unchanged in content.
