# Phase 4A.2 — Final Readiness and Architecture Decisions

**Status:** Analysis/planning report only. No implementation.  
**Date:** 2026-12-17 (finalization pass).  
**Repository:** `/mnt/d/docker/hris-management`.  
**Branch/HEAD:** `main` @ `f1107e498d6fd7483e31a877fd0faf85ce543df9` (`f1107e49`), in sync with `origin/main` (0 ahead, 0 behind).  
**Predecessors:** `docs/analysis/phase-4a-standalone-modernization-audit.md` (Phase 4A, NOT READY, 8 blockers) and `docs/analysis/phase-4a1-readiness-remediation.md` (Phase 4A.1, NOT READY).  
**Follow-up:** [`docs/analysis/phase-4a3-baseline-stabilization.md`](phase-4a3-baseline-stabilization.md).  
**Final gate:** **NOT READY FOR PHASE 4B**.

> This report records the completed full-suite baseline, classifies the remaining failures, and documents architecture decisions as proposed vs explicitly approved. It does **not** implement Phase 4B, does **not** upgrade Django/Python/PostgreSQL, does **not** change dependencies, Docker/CI, migrations, DB schema, production data, API contracts, or mobile code, and does **not** stage, commit, push, stash, reset, clean, restore, rebase, amend, or squash. All pre-existing user changes are preserved.

---

## 1. Git baseline and preservation (exact)

| Check | Evidence (2026-12-17) | Result |
|---|---|---|
| Repository path | `/mnt/d/docker/hris-management` | Confirmed |
| Branch | `git branch --show-current` → `main` | Confirmed |
| HEAD | `f1107e498d6fd7483e31a877fd0faf85ce543df9` | Confirmed; unchanged |
| `origin/main` | `f1107e498d6fd7483e31a877fd0faf85ce543df9` | Confirmed; same as HEAD |
| Ahead/behind | `git rev-list --left-right --count origin/main...HEAD` → `0 0` | In sync |
| Staged changes | No staged changes observed (`git diff --cached --stat` empty in Phase 4A.1 capture; no staging performed) | None |
| Unrelated changes preserved | 71 total porcelain entries: 63 tracked changes, 8 untracked entries (current snapshot). Includes pre-existing modified docs/mobile files and pre-existing untracked analysis/mobile files; also includes a broad set of tracked mobile UI/test changes present in the worktree at this finalization pass. **All preserved; none staged, reverted, deleted, or moved.** | Preserved |
| Destructive operations | None performed | Confirmed |

**Dirty-worktree note (blocker context):** The worktree is not clean. The earlier Phase 4A/4A.1 snapshot recorded 10 unrelated changes; the current snapshot records 71 entries (63 tracked, 8 untracked). This audit did not create or revert those changes. Phase 4B must not begin until the user decides how to isolate/handle this dirty worktree; any future implementation must use explicitly scoped commits and must never stage unrelated files.

---

## 2. Test environment and execution (authoritative)

| Item | Value |
|---|---|
| Command | `docker-compose exec -T web python manage.py test --verbosity=2 --noinput` |
| Runner mode | Sequential, isolated Django test runner; disposable test database created and destroyed by Django |
| Authoritative log (recorded) | `/tmp/opencode/phase4a1_full_backend_suite_final.log` (recorded start `2026-12-16T17:42:30+07:00`, end `2026-12-16T18:21:57+07:00`, exit `1`). **Note:** the raw `/tmp` log file is no longer present after the server restart/cleanup in this session; authoritative counts/outcomes below are the recorded final summary and per-case evidence captured in Phase 4A.1 and this finalization record. |
| Diagnostic log (recorded) | `/tmp/opencode/phase4a1/locale_diagnostic.log` — reran the 12 failing/error cases with `LANGUAGE_CODE=en-us` (recorded result: 12 tests, 28.041s, `FAILED (failures=1)`, exit `1`; only favicon case remained). Raw file also not present after restart. |
| Database used | Local Compose PostgreSQL service `db` (`postgres:16-alpine`, live dev server PostgreSQL 16.16). Django used disposable alias `test_hris_management` on the same container. `DATABASE_URL` pointed to local Compose DB `hris_management` (value not recorded). **No production DB/data used, read, or modified.** |
| Container/runtime env (recorded) | `DEBUG=1`, `HORILLA_ENV=development`, `LANGUAGE_CODE=id`, `TIME_ZONE=Asia/Jakarta`, `ALLOWED_HOSTS=localhost,127.0.0.1`, `HORILLA_SKIP_RELEASE_TASKS=0`; `DATABASE_URL`/`REDIS_URL` set to local Compose services (values not recorded); `DJANGO_SETTINGS_MODULE` unset in shell (`manage.py` supplies `horilla.settings`). |
| CI-equivalent delta | Prior CI-equivalent evidence used `DEBUG=0`, `HORILLA_ENV=test`, `LANGUAGE_CODE=en-us`, `TIME_ZONE=Asia/Kolkata`. Locale-sensitive differences are classified, not hidden. |
| Prior attempts (all disposable DB only) | 1) timeout exit `143`; 2) exit `2` because stale disposable `test_hris_management` was occupied (cleaned); 3) timeout exit `143` after 717 completed tests, orphaned process terminated, only disposable DB dropped; 4) exit `137` (SIGKILL) with no final summary; 5) authoritative run completed normally with final summary and exit `1`. No live DB data changed. |

## 3. Full suite result (authoritative)

| Metric | Value |
|---|---:|
| Discovered / executed | 3057 |
| Duration | 2048.749s |
| Passed (computed: 3057 - 11 - 1 - 1) | 3044 |
| Failures | 11 |
| Errors | 1 |
| Expected failures | 1 |
| Unexpected successes | 0 |
| Skipped | 0 (no `skipped=` token in final summary) |
| Exit code | 1 |
| Normal completion | Yes — Django printed final summary and destroyed `test_hris_management` |
| Gate (evidence completeness) | PASS (complete run, not partial) |
| Gate (green baseline) | FAIL (not green) |

**Interpretation:** The baseline is now evidence-complete. It is not a clean PASS. The 12 non-expected problem cases are classified below; no test was hidden, skipped, removed, or weakened.

---

## 4. Failure/error classification (all 12 + expected failure)

### 4.1 Summary

| Category | Count | Cases |
|---|---:|---|
| Environment/config — locale (`LANGUAGE_CODE=id`) test-expectation mismatch; passes under `en-us` diagnostic | 10 | Quick-date filter, half-day absent popovers (2), duplicate-mapping error text, overtime popover, pay-adjustment form choices/labels/actions (3), salary-structure detail rows/summary (2) |
| Application defect — locale-sensitive logic (real bug exposed by `id` locale) | 1 | `horilla_views.tests.test_quick_date_filters.QuickDateFilterTests.test_single_days_are_unchanged` (ERROR) |
| Local environment/artifact — copied `staticfiles` favicon residue; not a source defect | 1 | `hris_branding.tests.test_branding.BrandingTemplateNormalizationTests.test_no_upstream_template_owns_favicon_markup` |
| Expected failure (xFail) | 1 | Django reported `expected failures=1` in final summary (pre-existing; not a regression) |
| Total problem cases (non-expected) | 12 | 11 FAIL + 1 ERROR |

### 4.2 Per-case detail

| # | Test | Result | Key evidence (recorded) | Classification | Why / risk |
|---:|---|---|---|---|---|
| 1 | `horilla_views.tests.test_quick_date_filters.QuickDateFilterTests.test_single_days_are_unchanged` | ERROR | `ValueError: Single 'Yesterday' ('Kemarin') produced 2 days` at `backend/horilla_views/tests/test_quick_date_filters.py:116`; observed range `2026-12-15 00:00:00+07:00` to `2026-12-16 00:00:00+07:00` | **Application defect (locale-sensitive logic)** | The quick-date filter builds a single-day range using a localized weekday/day label/path that expands to 2 days under Indonesian locale (`Kemarin`). This is not merely an assertion-string mismatch; it is a behavior/logic defect triggered by non-`en-us` locale. Passes in the `en-us` diagnostic only because the locale-dependent path differs. **Needs code fix + locale-aware test coverage before clean green baseline.** |
| 2 | `attendance.tests.test_half_day_resolution.DayHoursSaveTests.test_the_absent_popover_lists_short_hours_days_with_what_was_worked` | FAIL | `AssertionError: 'Total Jam Kerja' not found in ...` (popover rendered Indonesian labels) | **Environment/config test-expectation mismatch (locale)** | Test expects English UI strings; rendered output is Indonesian under `LANGUAGE_CODE=id`. Passes under `en-us` diagnostic. Not a product defect by itself; indicates test is locale-fragile. |
| 3 | `attendance.tests.test_half_day_resolution.HalfDayLeaveNaturalTests.test_absent_popover_lists_the_half_absent_day` | FAIL | `AssertionError: 'Total Work Hours' not found in ...` | **Environment/config test-expectation mismatch (locale)** | Same locale-fragility pattern as #2; passes under `en-us` diagnostic. |
| 4 | `hris_branding.tests.test_branding.BrandingTemplateNormalizationTests.test_no_upstream_template_owns_favicon_markup` | FAIL | Assertion reports upstream favicon markup found in `/app/staticfiles/...` (local collected static artifact) | **Local environment/artifact (not source defect)** | Fails in the locale diagnostic as well (`FAILED (failures=1)` for the same case), proving it is not locale-related. Prior evidence (`test-results.md` REM-06 / CI residual docs) classifies this as local `staticfiles` residue (collectstatic copied Ionicons/dev-server HTML into named volume); clean checkout passes. **Do not weaken test; clean static volume/checkout for equivalent runs.** |
| 5 | `hris_organization.tests.test_ui_position_title_mapping.PositionTitleMappingUITestCase.test_duplicate_mapping_for_position_is_reported` | FAIL | `AssertionError: 'already has a job title mapping.' not found in ['Jabatan ini sudah memiliki pemetaan jabatan.']` | **Environment/config test-expectation mismatch (locale)** | Test expects English validation message; app correctly returns Indonesian localized message under `id`. Passes under `en-us` diagnostic. |
| 6 | `payroll.tests.test_overtime_slab_payslip.SlabPayslipTests.test_the_popover_lists_the_days` | FAIL | `AssertionError: '1 day' not found in ...` (localized count/string) | **Environment/config test-expectation mismatch (locale)** | Locale-formatted display string differs under `id`; passes under `en-us` diagnostic. |
| 7 | `payroll.tests.test_pay_adjustments.BulkFormTests.test_taxable_and_pre_tax_are_separate_inputs` | FAIL | `AssertionError: Lists differ: [('true', 'Ya'), ('false', 'Tidak')] != [('true', 'Yes'), ('false', 'No')]` | **Environment/config test-expectation mismatch (locale)** | Boolean choice labels rendered in Indonesian; passes under `en-us` diagnostic. |
| 8 | `payroll.tests.test_pay_adjustments.ViewTests.test_the_actions_menu_offers_delete_through_the_shared_dialogs` | FAIL | `AssertionError: 'Delete' not found in ...` | **Environment/config test-expectation mismatch (locale)** | UI action label localized; passes under `en-us` diagnostic. |
| 9 | `payroll.tests.test_pay_adjustments.ViewTests.test_the_tax_setting_is_just_yes_or_no_and_relabels_with_the_type` | FAIL | `AssertionError: 'Tidak' != 'No'` | **Environment/config test-expectation mismatch (locale)** | Same boolean-label localization; passes under `en-us` diagnostic. |
| 10 | `payroll.tests.test_salary_structure_detail.CalculationSummaryTests.test_a_flat_amount_reports_the_basis_it_actually_uses` | FAIL | `AssertionError: 'No' != 'Tidak'` | **Environment/config test-expectation mismatch (locale)** | Same boolean-label localization; passes under `en-us` diagnostic. |
| 11 | `payroll.tests.test_salary_structure_detail.ComponentRowsTests.test_each_row_carries_what_the_table_shows` | FAIL | `AssertionError: 'Ya' != 'Yes'` | **Environment/config test-expectation mismatch (locale)** | Same boolean-label localization; passes under `en-us` diagnostic. |
| 12 | `payroll.tests.test_salary_structure_detail.ComponentRowsTests.test_in_ctc_is_derived_from_what_the_component_is` | FAIL | `AssertionError: 'Ya' != 'Yes'` | **Environment/config test-expectation mismatch (locale)** | Same boolean-label localization; passes under `en-us` diagnostic. |

**Expected failure (1):** Django summary included `expected failures=1`; no unexpected success. This is pre-existing and was not changed.

### 4.3 Classification conclusion

- **No hidden/skipped/removed/weakened tests.** The suite completed normally.
- **10/12** non-expected cases are locale test-expectation mismatches under the development container's `LANGUAGE_CODE=id`; they pass under the `en-us` diagnostic.
- **1/12** is a real locale-sensitive application defect (quick-date filter single-day range under Indonesian label/path) — it errors under `id` and must be fixed.
- **1/12** is a local `staticfiles` artifact and also fails under `en-us` diagnostic; it is not a source regression but it blocks a green local full-suite signal on this dirty/runtime volume.
- Therefore the baseline is **evidence-complete but not green**. A clean-checkout, locale-controlled rerun after fixing case #1 would be required to claim a green baseline.

## 5. Architecture Decision Record (ADR) — proposed vs explicitly approved

**Approval status rule:** A decision is **APPROVED** only if the user explicitly approved it in this conversation. All items below are **PROPOSED / NOT APPROVED** unless marked otherwise. No recommendation here is an approval.

| ID | Decision | Proposed option (recommended) | Alternatives considered | Impact / risk | Approval status | Exact blocker if not approved |
|---|---|---|---|---|---|---|
| A | API/mobile `product` identity transition | Staged compatibility: (1) keep `product:"horilla"`, `api:1`; add additive fields (`product_id:"hris-management"`, `brand:"HRIS Management"`). (2) New mobile build accepts both and sends explicit opt-in for canonical value. (3) Roll out new mobile; keep legacy default/fallback until inventory confirms old clients upgraded. (4) Deprecate legacy only after explicit approval. | Big-bang backend rename to `hris-management`; coordinated same-day backend+mobile cutover; permanent dual contract with no deprecation date. | Backend-only rename breaks mobile bootstrap before login (`auth_api.dart` / `auth_models.dart` both reject non-`horilla`). No deployed fleet inventory found. | **PROPOSED — NOT APPROVED** | User must approve the staged contract, opt-in mechanism, rollout window, and deprecation criteria before any API/mobile identity change. |
| B | Python target policy | Target **Python 3.14.11** (conservative, Django 6.1/DRF-supported) after dependency remediation and full disposable-stack validation. Keep Python 3.12 baseline until then. Defer 3.15. | Jump directly to Python 3.15.3; stay on 3.12 indefinitely; move to 3.13 first. | 3.14 has verified cp314 wheels for key compiled pins but runtime/import validation not executed (spaCy/model import-time path is high risk). 3.15 is not blocked by spaCy 3.8.18 metadata alone (`<3.16`) but remains blocked by project policy/header, `preshed==3.0.13`/model coupling, and lack of validation. | **PROPOSED — NOT APPROVED** | User must approve 3.14.x as target (or explicitly choose 3.13/3.15/defer) and authorize the dependency/spaCy policy review needed for that target. |
| C | Dependency upgrade strategy | Staged, evidence-first upgrades on a disposable target stack: inventory -> unblock critical Django 6.1/Python 3.14 metadata blockers (`django-apscheduler`, `drf-yasg`, `djangorestframework-simplejwt`, `django-import-export`, `django-model-utils`, `django-storages`, `swapper`, `django-redis`, etc.) -> upgrade/replace with tests per component -> full suite green. No blind upgrades. | Upgrade everything at once; stay pinned forever; replace blockers without compatibility tests. | Several blockers have no compatible latest release or require major-version jumps. `drf-yasg` affects schema/tests; `swapper`/auth-related packages are migration-sensitive; `django-apscheduler` has no newer release found. | **PROPOSED — NOT APPROVED** | User must authorize a dependency-remediation phase, including acceptable replacements/major bumps and test gates; no package changes before approval. |
| D | Internal `horilla` namespace strategy | **Preserve internal `horilla` namespace for v1.0.0.** Keep `backend/horilla` package, `horilla.settings/urls/wsgi/asgi`, `horilla_*` app labels, `AUTH_USER_MODEL="horilla_auth.HorillaUser"`, migration history, table/content-type/permission identities. Introduce HRIS facades/aliases only (identity module, env aliases, additive API fields). | Rename package/apps now; big-bang migration rewrite; parallel new app labels with data migration. | 338 migrations, 1115 FKs, swappable auth dependencies, content types/permissions, management commands, template/static namespaces. Rename risks data corruption/orphaned permissions/boot failure. | **PROPOSED — NOT APPROVED** | User must explicitly approve “preserve internal horilla namespace for v1.0.0” (or approve a separate rename project with migration plan). No rename may start without that approval. |
| E | PostgreSQL target and rehearsal | Keep PostgreSQL 16 as baseline (supported until 2028-11-09). Rehearse PG19.0 on a disposable clone/restore using `pg_dump -Fc`/`pg_restore --no-owner --no-privileges`, new named volume/Compose project, then run Django checks/migrations/full suite/smoke queries. No in-place prod upgrade without rehearsal PASS and rollback plan. | Upgrade Compose image directly to PG19 now; use `pg_upgrade` without rehearsal; remain on PG16 with no plan. | PG19 is supported but un-rehearsed in this repo. Driver/planner/extensions/role/locale differences can break restore or runtime. No production DB inventory in repo. | **PROPOSED — NOT APPROVED** | User must approve PG19 as target and authorize a disposable rehearsal (and later cutover window/rollback criteria). No DB image change before rehearsal PASS. |
| F | Legal/branding boundary for “remove Horilla references” | Classify before replacing: (a) **Branding/UI/docs marketing** -> may be rebranded to HRIS Management in controlled commits. (b) **Runtime/API/migration/internal namespace** -> preserve/compat-shim only (see A/D). (c) **Legal/attribution/history** -> preserve verbatim: LICENSEs, NOTICE, UPSTREAM, copyright headers, third-party notices, historical migration references. (d) Resolve font-license evidence (Plus Jakarta Sans / JetBrains Mono) before v1.0.0 distribution. | Global search-and-replace “Horilla” -> “HRIS”; remove attribution to look independent; rewrite migration history. | Global replace will break runtime/contracts/legal compliance. Removing required notices creates legal risk. Font license evidence remains unresolved. | **PROPOSED — NOT APPROVED** | User must approve this classification boundary and confirm required legal notices remain untouched; user/legal owner must resolve font-license evidence before release. |

## 6. Outstanding approvals required (explicit user decision needed)

| # | Approval needed | Why | Default if not approved |
|---:|---|---|---|
| 1 | Authorize/deny Phase 4B start | Gate is NOT READY; dirty worktree + failing baseline + unresolved ADRs | **No Phase 4B.** Remain in audit/remediation planning only. |
| 2 | Dirty-worktree handling policy | 71 unrelated preserved changes (63 tracked, 8 untracked) contaminate commit scope risk | Leave untouched; no staging/clean/stash; require isolated/scope-controlled commits before any implementation. |
| 3 | ADR A — API/mobile product identity contract | Runtime contract (`product:"horilla"`) is enforced by mobile before login | No API/mobile identity change. |
| 4 | ADR B — Python target policy | 3.14.x candidate only; 3.15 blocked by project policy/coupling | Stay on Python 3.12 baseline. |
| 5 | ADR C — Dependency remediation scope | Blockers prevent Django 6.1/Python 3.14 support | No dependency upgrades/changes. |
| 6 | ADR D — Internal namespace preservation | Renames are migration/content-type/auth-breaking | Preserve internal `horilla` namespace. |
| 7 | ADR E — PostgreSQL target/rehearsal | PG19 unrehearsed; PG16 still supported | Stay on PostgreSQL 16; no image change. |
| 8 | ADR F — Legal/branding boundary | Legal notices must be preserved; font license unresolved | No mass rebrand; preserve notices/attribution. |
| 9 | Locale-baseline policy | 10 locale-expectation failures + 1 real locale defect + 1 local staticfiles artifact | Fix case #1 (real defect), decide locale strategy for tests (run/normalize under supported locales), clean static artifact; rerun full suite before claiming green. |

## 7. Proposed Phase 4B implementation sequence (ONLY IF explicitly approved later)

No Phase 4B work is authorized now. If approved after blockers are cleared, use small, scoped commits (each with focused tests, no unrelated staging):

| Order | Scope | Preconditions | Exit gate |
|---:|---|---|---|
| P0 | Baseline remediation | User approves dirty-worktree handling; fix case #1 locale defect; clean local staticfiles artifact or run in clean checkout; decide locale matrix | Full suite green on approved locale/env matrix (disposable DB) |
| P1 | Identity facade (internal-safe) | ADR D/F approved | Add HRIS identity/version facade; legacy `horilla.__version__` re-export; tests pass |
| P2 | Additive API contract | ADR A approved | Add additive fields only; keep `product:"horilla"` and `api:1`; contract tests pass |
| P3 | Env alias compatibility | ADR D approved | Prefer `HRIS_*`, fallback to `HORILLA_*`; tests pass |
| P4 | User-facing branding only | ADR F approved | Centralized UI/docs branding changes; no legal/migration/runtime-contract changes; tests pass |
| P5 | Mobile compatibility rollout | ADR A + deployed inventory + mobile approval | New mobile accepts both identities/opt-in; rollout verified |
| P6 | Dependency/stack modernization (separate phase) | ADR B/C/E approved; disposable rehearsal env | Staged dep upgrades, Python 3.14/Django 6.1 validation, PG19 rehearsal, full regression green |
| P7 | Legacy contract deprecation | ADR A stage-4 approved after rollout evidence | Controlled deprecation only; no forced break |

**Explicit exclusions until separately approved:** dependency upgrades, Python/Django/Postgres version changes, Docker/CI changes, migration/schema edits, app-label/auth-model renames, mobile source changes, production data operations.

## 8. Readiness matrix

| Area | Status | Evidence | Severity | Blocks Phase 4B? |
|---|---|---|---|---|
| Git baseline identified | PASS | `main`@`f1107e49`, synced with `origin/main` (`0 0`) | LOW | No |
| No destructive git actions / preservation | PASS | No stage/commit/push/stash/reset/clean/restore; dirty worktree preserved | CRITICAL | No (constraint met) |
| Worktree clean for implementation | FAIL | 71 porcelain entries (63 tracked, 8 untracked) | HIGH | **Yes** |
| Full suite executed to completion | PASS | 3057 tests, 2048.749s, summary printed, exit 1, test DB destroyed | HIGH | No |
| Full suite green baseline | FAIL | 3044 pass, 11 fail, 1 error, 1 xfail, 0 skip | CRITICAL | **Yes** |
| Failure classification complete | PASS | 10 locale-expectation mismatches, 1 locale-sensitive app defect, 1 local staticfiles artifact, 1 xfail | HIGH | No |
| Real app defect triaged | FAIL (unfixed) | Case #1 quick-date filter `Kemarin` single-day range errors under `id` | HIGH | **Yes** (for green baseline) |
| Local artifact noise controlled | FAIL | Case #4 favicon/staticfiles artifact fails even under `en-us` diagnostic | MEDIUM | **Yes** (for clean local green signal) |
| ADR A API/mobile contract approved | FAIL | Proposed only | CRITICAL | **Yes** for identity changes |
| ADR B Python target approved | FAIL | Proposed only | HIGH | **Yes** for Python upgrade |
| ADR C Dependency remediation approved | FAIL | Proposed only | CRITICAL | **Yes** for stack upgrade |
| ADR D Internal namespace preservation approved | FAIL | Proposed only | CRITICAL | **Yes** for any namespace decision |
| ADR E PostgreSQL rehearsal/target approved | FAIL | Proposed only | HIGH | **Yes** for DB upgrade |
| ADR F Legal/branding boundary approved | FAIL | Proposed only | HIGH | **Yes** for rebrand scope |
| Deployed mobile inventory known | FAIL | No fleet inventory evidenced | HIGH | **Yes** for product-contract cutover |
| Font license evidence resolved | FAIL | Plus Jakarta Sans / JetBrains Mono evidence unresolved | HIGH | **Yes** for v1.0.0 distribution |

## 9. Exact blockers (must be resolved before Phase 4B)

1. **No explicit user approval** for Phase 4B start or for ADRs A–F (all proposed only).
2. **Dirty worktree not implementation-safe:** 71 unrelated preserved changes (63 tracked, 8 untracked) on `main`.
3. **Full backend baseline not green:** authoritative run exit `1` (3057 run, 3044 pass, 11 fail, 1 error, 1 expected failure, 0 skip).
4. **Real locale-sensitive defect unfixed:** `horilla_views.tests.test_quick_date_filters.QuickDateFilterTests.test_single_days_are_unchanged` errors under `LANGUAGE_CODE=id` (`Single 'Yesterday' ('Kemarin') produced 2 days`).
5. **Local staticfiles artifact blocks clean signal:** `hris_branding.tests.test_branding.BrandingTemplateNormalizationTests.test_no_upstream_template_owns_favicon_markup` fails in authoritative `id` run and in `en-us` diagnostic.
6. **Locale/test policy unresolved:** 10 tests are locale-expectation-fragile under `id` while passing under `en-us`; supported locale matrix and test expectations need an approved decision.
7. **API/mobile contract unresolved:** changing `product:"horilla"` breaks deployed/old mobile bootstrap before login; no staged-compat approval or deployed-client inventory.
8. **Stack-upgrade path unresolved:** dependency metadata blockers, Python policy, and PG19 rehearsal remain unapproved/unexecuted.
9. **Legal release item unresolved:** font license evidence for bundled Plus Jakarta Sans / JetBrains Mono not confirmed.

## 10. Final verdict

**Final gate: NOT READY FOR PHASE 4B.**

Phase 4A.2 is evidence-complete: the full backend suite completed normally on a disposable test database with authoritative counts and classified failures. However, the baseline is not green, one real locale-sensitive defect remains, local staticfiles noise remains, the worktree is dirty, and all architecture decisions (A–F) remain proposed without explicit approval. No Phase 4B implementation is authorized.

**Stop condition met:** report produced; no product/config/dependency/Docker/CI/DB/migration/mobile changes; no staging; no commit; no push.
