# Phase 4A.3 — Baseline Stabilization

**Status:** **PASS** for Phase 4A.3 baseline stabilization. This is **not** authorization for Phase 4B.  
**Date:** 2026-12-21.  
**Repository:** `/mnt/d/docker/hris-management`.  
**Branch/HEAD:** `main` @ `f1107e498d6fd7483e31a877fd0faf85ce543df9`, still in sync with `origin/main` (`0 0`).  
**Authority:** `docs/analysis/phase-4a2-final-readiness-and-architecture-decisions.md` (authoritative pre-Phase-4A.3 baseline: `3057` run, `3044` pass, `11` fail, `1` error, `1` expected failure, `0` skipped, exit `1`) and `docs/analysis/phase-4a1-readiness-remediation.md`.  
**Final gate:** Phase 4A.3 PASS; **Phase 4B remains NOT APPROVED / NOT STARTED**. ADRs A–F from Phase 4A/4A.1/4A.2 remain **PROPOSED — NOT APPROVED**.

> This report records only the Phase 4A.3 baseline-stabilization work: the locale-sensitive quick-date defect fix, explicit locale intent in fragile test expectations, the staticfiles/source-template distinction, and the resulting green full-suite evidence. It does not change dependencies, Django/Python/PostgreSQL versions, Docker product branding, API/mobile identity, app labels, `AUTH_USER_MODEL`, DB schema, or existing migrations. No test was hidden, skipped, removed, or weakened. No production data was used.

---

## 1. Git baseline and preservation

| Check | Evidence | Result |
|---|---|---|
| Branch | `git branch --show-current` → `main` | Unchanged |
| HEAD | `git rev-parse HEAD` → `f1107e498d6fd7483e31a877fd0faf85ce543df9` | Unchanged |
| `origin/main` | `git rev-list --left-right --count origin/main...HEAD` → `0 0` | In sync |
| Staged changes | `git diff --cached --stat` empty | None |
| Destructive git operations | No reset, clean, restore, stash, rebase, amend, squash, force-push, stage, commit, or push performed | Confirmed |
| Pre-existing worktree state | Phase 4A.2 recorded `71` porcelain entries (63 tracked, 8 untracked), including pre-existing docs and mobile changes. All were preserved. Current review confirms those docs/mobile changes are still present. | Preserved |
| Phase 4A.3 touched files | 8 backend files: `horilla_views/cbv_methods.py`, `horilla_views/tests/test_quick_date_filters.py`, `attendance/tests/test_half_day_resolution.py`, `hris_branding/tests/test_branding.py`, `hris_organization/tests/test_ui_position_title_mapping.py`, `payroll/tests/test_overtime_slab_payslip.py`, `payroll/tests/test_pay_adjustments.py`, `payroll/tests/test_salary_structure_detail.py`; this report; and a link-only cross-reference in the Phase 4A.2 report. | Scoped |

**Dirty-worktree note:** The worktree remains dirty by design. No unrelated mobile/docs change was overwritten or staged.

---

## 2. Test environment and execution

| Item | Value |
|---|---|
| Runtime | Local Compose `web` service, `DEBUG=1`, `HORILLA_ENV=development`, `LANGUAGE_CODE=id`, `TIME_ZONE=Asia/Jakarta` (confirmed in `.env`) |
| Database | Local Compose PostgreSQL `db`; Django disposable alias `test_hris_management`. Created and destroyed by the test runner for every run. No production DB/data used, read, or modified. |
| Post-run DB check | `SELECT 1 FROM pg_database WHERE datname='test_hris_management'` returned no rows after the final run. Disposable DB was destroyed. |
| Runner | Django sequential test runner, `python manage.py test --noinput` |
| Full-suite command | `docker-compose exec -T web python manage.py test --noinput --verbosity=1` (inherited container locale `id`) |
| Authoritative final full-suite log | `/tmp/opencode/phase4a3/full_suite_final2.log` |
| Corroborating earlier green runs | `/tmp/opencode/phase4a3/full_suite.log`, `/tmp/opencode/phase4a3/full_suite_final.log` |
| Targeted/module logs | `/tmp/opencode/phase4a3/affected/individual_id.log`, `quick_date_module.log`, `quick_date_module_en.log`, `half_day_resolution_id_final.log`, `locale_fix_verify_id2.log`, `favicon_id.log` |
| Check logs | `/tmp/opencode/phase4a3/django_check_final2.log`, `/tmp/opencode/phase4a3/makemigrations_check_final2.log` |

---

## 3. Scope A — real quick-date defect

### 3.1 Symptom and root cause

Phase 4A.2 recorded `horilla_views.tests.test_quick_date_filters.QuickDateFilterTests.test_single_days_are_unchanged` as the one real application defect: under Indonesian locale a single-day definition produced a two-day range. Current reproduction before the fix showed the same locale coupling in a different form: the test looked up English labels (`Yesterday`/`Today`/`Tomorrow`) while the menu rendered localized labels (`Kemarin`/`Hari ini`), producing `KeyError: 'Today'`.

Root cause was not a translation string: range semantics were entangled with translated menu labels and an implicit single-day path. The fix removes label/locale from range resolution entirely.

### 3.2 Code fix

`backend/horilla_views/cbv_methods.py`:

- Added `resolve_quick_date_range(today, start_offset, end_offset)`.
- Range semantics now come only from numeric offsets and `timezone.localdate()` — no translated labels are consulted.
- `end_offset is None` explicitly means a single calendar day: `start == end`, `single_day=True`, rendered into the exact-date field with from/to cleared.
- Week ranges keep their existing Monday/default week-start and 7-day behavior.
- Multi-day ranges keep `start`/`end` field behavior; `end or start` fallback was removed because `resolve_quick_date_range` always returns a concrete end date.

No hardcoded locale strings were added. Timezone-aware configured-local-date behavior is preserved (`timezone.localdate()` still supplies `today`).

### 3.3 Regression coverage

`backend/horilla_views/tests/test_quick_date_filters.py`:

- `test_single_days_are_unchanged` now keys produced ranges by stable `(start_offset, end_offset)` via `ranges_by_offset()` instead of translated labels, and asserts exact one-day results in both `en` and `id` using `translation.override`.
- Directly asserts `resolve_quick_date_range(..., end_offset=None)` returns `single_day=True` and `start == end` for Yesterday/Today/Tomorrow.
- Added `test_single_day_ranges_cross_month_and_year_boundaries` for `en`/`id` across month and year boundaries.
- Existing week/range tests were retained unchanged.

### 3.4 Evidence

| Run | Result |
|---|---|
| `LANGUAGE_CODE=id`, `horilla_views.tests.test_quick_date_filters` | 9 tests, `OK`, exit `0` (`quick_date_module.log`) |
| `LANGUAGE_CODE=en-us`, `horilla_views.tests.test_quick_date_filters` | 9 tests, `OK`, exit `0` (`quick_date_module_en.log`) |
| Explicit affected-test run under `id` (both single-day tests) | `OK`, exit `0` (`affected/individual_id.log`) |

---

## 4. Scope B — explicit locale intent in fragile test expectations

No production translation files were changed. No global English forcing was introduced. Tests either assert translated catalog values, assert locale-independent semantic behavior, or use a narrow `translation.override("en")` only where the original test explicitly pinned English copy/date rendering.

| Phase 4A.2 case | Test | Resolution | Locale coverage |
|---:|---|---|---|
| 2 | `attendance.tests.test_half_day_resolution.DayHoursSaveTests.test_the_absent_popover_lists_short_hours_days_with_what_was_worked` | Date asserted with Django `date_format(WEDNESDAY, "D, d M Y")` under the active locale; label asserted via `gettext("Short hours")`; worked/required hours still asserted. | Both locales by active-locale semantics; module verified under `id`. |
| 3 | `attendance.tests.test_half_day_resolution.HalfDayLeaveNaturalTests.test_absent_popover_lists_the_half_absent_day` | Locale-formatted date plus `gettext("Half")` badge; half-absent-day listing behavior retained. | Both locales by active-locale semantics; module verified under `id`. |
| 5 | `hris_organization.tests.test_ui_position_title_mapping.PositionTitleMappingUITestCase.test_duplicate_mapping_for_position_is_reported` | Replaced English message substring with locale-independent field-error assertion (`job_position` has an error) plus unchanged "no duplicate created" count assertion. | Locale-independent; verified under `id`. |
| 6 | `payroll.tests.test_overtime_slab_payslip.SlabPayslipTests.test_the_popover_lists_the_days` | Popover render wrapped in `translation.override("en")` because the test pins English heading/date copy; day-by-day content assertions retained. | Explicit `en` copy contract; full suite under container `id` passes. |
| 7 | `payroll.tests.test_pay_adjustments.BulkFormTests.test_taxable_and_pre_tax_are_separate_inputs` | Labels/choices compared to active-locale `gettext` catalog values; field names/order retained. | Both locales by active-locale catalog. |
| 8 | `payroll.tests.test_pay_adjustments.ViewTests.test_the_actions_menu_offers_delete_through_the_shared_dialogs` | Delete label compared to active-locale `gettext("Delete")`; bulk-delete dialog wiring/reverse URL assertions retained. | Both locales by active-locale catalog. |
| 9 | `payroll.tests.test_pay_adjustments.ViewTests.test_the_tax_setting_is_just_yes_or_no_and_relabels_with_the_type` | Yes/No choice labels compared to active-locale `gettext`; DOM/JS data-label contract unchanged. | Both locales by active-locale catalog. |
| 10 | `payroll.tests.test_salary_structure_detail.CalculationSummaryTests.test_a_flat_amount_reports_the_basis_it_actually_uses` | `"No"` compared to `gettext("No")`. | Both locales by active-locale catalog. |
| 11 | `payroll.tests.test_salary_structure_detail.ComponentRowsTests.test_each_row_carries_what_the_table_shows` | Locale-rendered calculation/taxable/proration assertions wrapped in `translation.override("en")` to preserve the explicit English table-copy contract; code/type assertions retained. | Explicit `en` copy contract. |
| 12 | `payroll.tests.test_salary_structure_detail.ComponentRowsTests.test_in_ctc_is_derived_from_what_the_component_is` | CTC Yes/Employer display assertions wrapped in `translation.override("en")`; `—` assertion unchanged. | Explicit `en` copy contract. |

Additional hardening (not one of the 12 Phase 4A.2 cases): `payroll.tests.test_pay_adjustments.ViewTests.test_bulk_delete_removes_drafts_and_names_what_it_could_not` now wraps the message-producing request in `translation.override("en")` while keeping the exact user-facing message assertions and deletion effects. This removes a latent locale dependency without changing behavior.

### Evidence

| Run | Result |
|---|---|
| 14 explicit affected/regression tests under `LANGUAGE_CODE=id` | 14 tests, `OK`, exit `0` (`affected/individual_id.log`) |
| `attendance.tests.test_half_day_resolution` under `id` | 55 tests, `OK`, exit `0` (`half_day_resolution_id_final.log`) |
| `hris_organization.tests.test_ui_position_title_mapping` + `payroll.tests.test_pay_adjustments` under `id` | 132 tests, `OK`, exit `0` (`locale_fix_verify_id2.log`) |
| Full default suite under inherited `LANGUAGE_CODE=id` | `OK`, exit `0` (section 7) |

---

## 5. Scope C — staticfiles/source-template distinction

`backend/hris_branding/tests/test_branding.py::BrandingTemplateNormalizationTests::test_no_upstream_template_owns_favicon_markup` previously scanned every `.html` under the backend root. In Docker, `STATIC_ROOT = BASE_DIR / "staticfiles"` is a named volume mounted inside that root, and `collectstatic` copies vendor HTML containing favicon/`theme-color` markup there. The old skip only excluded path part `"static"`, not `"staticfiles"`, so generated output was treated as an upstream template owner.

Resolution:

- The test now excludes generated/runtime artifact path parts: `staticfiles`, `media`, `static`, `node_modules`, `.venv`, and the branding owner directory `hris_branding`.
- The source-template contract remains intact: any real upstream template with icon/theme-color markup must still include `{% include "hris_branding/branding_head.html" %}`, and `assertGreater(checked, 20)` still guards against over-excluding sources.
- No test was skipped, weakened, removed, or broadened to accept missing includes.
- No persistent volume, named volume, or unrelated artifact was deleted or modified. The test passes in the real running container against the mounted `/app/staticfiles` volume.

**Evidence:** `LANGUAGE_CODE=id`, `hris_branding.tests.test_branding.BrandingTemplateNormalizationTests.test_no_upstream_template_owns_favicon_markup` → 1 test, `OK`, exit `0` (`favicon_id.log`).

---

## 6. Checks and migration drift

| Check | Command | Result | Log |
|---|---|---|---|
| Django system check | `python manage.py check` | `System check identified no issues (0 silenced).` exit `0` | `django_check_final2.log` |
| Migration drift | `python manage.py makemigrations --check --dry-run` | `No changes detected`, exit `0` | `makemigrations_check_final2.log` |

No migration files, schema, or existing migration history were changed.

---

## 7. Final full sequential default-suite result

| Metric | Value |
|---|---:|
| Command | `docker-compose exec -T web python manage.py test --noinput --verbosity=1` |
| Discovered / executed | 3058 |
| Duration | 2427.923s |
| Normal passes (computed: 3058 - 1 expected failure) | 3057 |
| Failures | 0 |
| Errors | 0 |
| Expected failures | 1 |
| Unexpected successes | 0 |
| Skipped | 0 (no `skipped=` token in final summary) |
| Exit code | 0 |
| Normal completion | Yes — Django printed the final summary and destroyed `test_hris_management` |
| Disposable DB cleanup | Confirmed no `test_hris_management` database remained after the run |

Authoritative final summary from `/tmp/opencode/phase4a3/full_suite_final2.log`:

```text
Ran 3058 tests in 2427.923s

OK (expected failures=1)
Destroying test database for alias 'default'...
EXIT_CODE=0
```

The single expected failure is pre-existing (recorded in Phase 4A.2) and is not a regression. Discovery increased from 3057 to 3058 because one boundary regression test was added in Phase 4A.3.

---

## 8. Gate review

| PASS criterion | Result | Evidence |
|---|---|---|
| Real quick-date defect fixed and covered | PASS | Locale-independent resolver; `en`/`id` assertions; direct single-day invariant; month/year boundaries (section 3) |
| Locale-sensitive test expectations made explicit | PASS | 10 cases resolved without product translation changes or global English forcing (section 4) |
| Staticfiles contamination resolved reproducibly without weakening | PASS | Source/generated distinction; real in-container named-volume run passes; no volume deletion (section 5) |
| Full default backend suite exit code 0 | PASS | 3058 run, `OK`, exit `0` (section 7) |
| No silent skips/weakening/reduced discovery | PASS | 0 skipped; 0 tests removed; one added test; expected failure unchanged |
| Django checks pass | PASS | `0 silenced`, exit `0` (section 6) |
| Migration drift check passes | PASS | `No changes detected`, exit `0` (section 6) |
| Pre-existing worktree preserved | PASS | No staging/commit/push/destructive git; all pre-existing docs/mobile/untracked changes retained (section 1) |

---

## 9. Final verdict and boundary

**Phase 4A.3 baseline stabilization: PASS.**

The pre-Phase-4A.3 authoritative baseline was not green (`3057` run, exit `1`). After the scoped fixes and regression coverage in this phase, the final default sequential backend suite is green (`3058` run, exit `0`, `1` pre-existing expected failure, `0` skipped). All PASS criteria in section 8 are satisfied.

This verdict is limited to the backend test baseline. It does **not**:

- authorize Phase 4B implementation;
- approve any ADR from Phase 4A/4A.1/4A.2;
- change the supported locale policy beyond making individual test intent explicit;
- change product translations, dependencies, versions, Docker branding, API/mobile identity, DB schema, or migrations;
- stage, commit, or push any change.

**Next step requires separate user authorization.** No Phase 4B work was started.
