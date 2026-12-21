# Git Change Grouping Before Phase 4B

**Status:** Read-only inventory and commit plan; no files were staged or committed during the initial inspection.  
**Date:** 2026-12-21.  
**Repository:** `/mnt/d/docker/hris-management`.  
**Branch/HEAD at inventory:** `main` @ `f1107e498d6fd7483e31a877fd0faf85ce543df9`.  
**`origin/main`:** same SHA; ahead/behind `0 0`.  
**Initial worktree:** `81` porcelain entries (71 tracked modifications, 0 staged, 10 untracked). This report itself is the 82nd entry and is included below as an added file in G2.

> This report is an inventory and grouping plan only. It does not authorize mobile identity changes, API/mobile product-contract changes, dependency upgrades, Django/PostgreSQL upgrades, app-label renames, migration edits, production data operations, pushes, or destructive Git operations.

---

## 1. Exact Git baseline

| Check | Evidence | Result |
|---|---|---|
| Branch | `git branch --show-current` -> `main` | Expected |
| HEAD | `git rev-parse HEAD` -> `f1107e498d6fd7483e31a877fd0faf85ce543df9` | Expected baseline |
| Upstream | `origin/main` | Same SHA |
| Ahead/behind | `git rev-list --left-right --count origin/main...HEAD` -> `0 0` | In sync |
| Staged | `git diff --cached --name-status` empty | None |
| Unstaged tracked | `git diff --name-status` -> 71 modified files | No deletions/renames |
| Untracked | `git ls-files --others --exclude-standard` -> 10 files | All documentation/config |
| Diff stat | 71 files changed, 332 insertions(+), 106 deletions(-) | Read before staging |
| Conflicts | `git ls-files -u` empty | None |

Evidence snapshots: `/tmp/opencode/phase4b/git_state.txt`, `status_porcelain.txt`, `tracked_modified.txt`, `staged.txt`, `untracked.txt`, `diff_stat.txt`, `diff_numstat.txt`, and `full_unstaged_diff.patch`.

---

## 2. Logical change groups

| Group | Name | Files | Safe to commit | Rationale |
|---|---|---:|---|---|
| G1 | Phase 4A.3 backend baseline stabilization | 10 | Yes | One validated workstream: quick-date fix, locale-intent tests, generated-artifact test distinction, and its report/cross-reference. |
| G2 | Historical QA and architecture documentation | 9 | Yes | Documentation-only records; no runtime, schema, API, or mobile behavior. Includes this report. |
| G2b | Residual remediation report with credential-like literal | 1 | No | Contains a literal `DB_INIT_PASSWORD` value; leave uncommitted pending owner decision/redaction. |
| G3 | Mobile compat UI import migration | 62 | No | Incomplete/unsafe: duplicate imports, `any` dependency pins, SDK floor bumps in lockfile, and no mobile validation. Leave untouched. |

No HRIS Employee Management, Organization Structure, Employee Movement, Backend API, Docker/Infrastructure/CI, or Other/Unclear implementation changes exist in this worktree. The mobile group is a separate UI-tooling workstream, not a Phase 4A/4B identity implementation.

---

## 3. Complete file inventory

Change types are `modified` for tracked-dirty files and `added` for untracked files. No deleted or renamed files were found.

| # | Path | Type | Functional purpose / module | Dependencies | Group | Safe | Overlap |
|---:|---|---|---|---|---|---|---|
| 1 | `backend/attendance/tests/test_half_day_resolution.py` | modified | Locale-intent assertions for absent-popover date/badge copy; attendance popover tests. (attendance; Django date_format/gettext) | attendance; Django date_format/gettext | G1 | Yes | Low — test-only; validated under id. |
| 2 | `backend/horilla_views/cbv_methods.py` | modified | Added locale-independent quick-date resolver and exact single-day invariant. (horilla_views; timezone.localdate; quick-date ranges) | horilla_views; timezone.localdate; quick-date ranges | G1 | Yes | Low — production fix covered by G1 tests. |
| 3 | `backend/horilla_views/tests/test_quick_date_filters.py` | modified | Regression tests keyed by stable offsets; en/id and month/year boundary coverage. (cbv_methods; QUICK_DATE_RANGES) | cbv_methods; QUICK_DATE_RANGES | G1 | Yes | Low — depends on G1 production fix. |
| 4 | `backend/hris_branding/tests/test_branding.py` | modified | Source-template favicon contract now excludes generated/staticfiles artifacts. (hris_branding; STATIC_ROOT named volume) | hris_branding; STATIC_ROOT named volume | G1 | Yes | Low — test-only; validated in container. |
| 5 | `backend/hris_organization/tests/test_ui_position_title_mapping.py` | modified | Locale-independent duplicate-mapping form error assertion. (hris_organization form validation) | hris_organization form validation | G1 | Yes | Low — test-only. |
| 6 | `backend/payroll/tests/test_overtime_slab_payslip.py` | modified | Explicit en rendering contract for popover copy/date. (payroll popover template) | payroll popover template | G1 | Yes | Low — test-only. |
| 7 | `backend/payroll/tests/test_pay_adjustments.py` | modified | Explicit locale catalog/override assertions for labels, choices, and messages. (payroll forms/views/messages) | payroll forms/views/messages | G1 | Yes | Low — test-only. |
| 8 | `backend/payroll/tests/test_salary_structure_detail.py` | modified | gettext/en-rendered calculation summary and component-row assertions. (payroll salary structure) | payroll salary structure | G1 | Yes | Low — test-only. |
| 9 | `docs/analysis/phase-4a3-baseline-stabilization.md` | added | Required Phase 4A.3 PASS report with full evidence and boundary. (G1 backend files; Phase 4A.2 report) | G1 backend files; Phase 4A.2 report | G1 | Yes | Documentation only. |
| 10 | `docs/analysis/phase-4a2-final-readiness-and-architecture-decisions.md` | modified | Link-only follow-up cross-reference to the Phase 4A.3 report. (Phase 4A.3 report) | Phase 4A.3 report | G1 | Yes | Low — link only; original findings unchanged. |
| 11 | `docs/analysis/backend-ci-fix.md` | modified | Historical CI fix commit hash and file provenance note. (Past CI workstream) | Past CI workstream | G2 | Yes | Historical docs; no code. |
| 12 | `docs/testing/test-results.md` | modified | Chronological QA evidence additions for CI/residual workstreams. (Past CI/remediation workstreams) | Past CI/remediation workstreams | G2 | Yes | Historical QA record; no code. |
| 13 | `docs/analysis/backend-ci-residual-failures.md` | added | Forensic audit of residual backend failures. (test-results.md history) | test-results.md history | G2 | Yes | Historical docs. |
| 14 | `docs/analysis/backend-ci-residual-remediation.md` | added | Verification report for three residual remediations; includes a literal `DB_INIT_PASSWORD` command example. (residual-failures.md) | residual-failures.md | G2b | No | Credential-like literal; requires owner decision/redaction. |
| 15 | `docs/analysis/phase-2-final-verification.md` | added | Phase 2 final verification/evidence consolidation. (test-results.md history) | test-results.md history | G2 | Yes | Historical docs. |
| 16 | `docs/analysis/phase-3a-organization-design.md` | added | Phase 3A organization design draft; explicitly design-only. (Organization module planning) | Organization module planning | G2 | Yes | Historical design docs. |
| 17 | `docs/analysis/phase-4a-standalone-modernization-audit.md` | added | Phase 4A audit: readiness NOT READY, identity/decision inventory. (Phase 4A record) | Phase 4A record | G2 | Yes | Predecessor of G1/Phase 4B. |
| 18 | `docs/analysis/phase-4a1-readiness-remediation.md` | added | Phase 4A.1 readiness and dependency/decision analysis. (Phase 4A record) | Phase 4A record | G2 | Yes | Predecessor of G1/Phase 4B. |
| 19 | `docs/analysis/rebranding-audit.md` | added | Repository rebranding audit and legal/identity boundary planning. (Phase 4B planning) | Phase 4B planning | G2 | Yes | Overlaps Phase 4B conceptually; documentation only. |
| 20 | `docs/analysis/git-change-grouping-before-phase-4b.md` | added | This Git inventory, classification, and commit plan report. (All groups) | All groups | G2 | Yes | Self-referential only. |
| 21 | `mobile/horilla_mobile/.gitignore` | modified | Ignore generated .widget_preview/ tooling artifacts. (mobile tooling) | mobile tooling | G3 | No | Low Depends on G3 validation. |
| 22 | `mobile/horilla_mobile/lib/app.dart` | modified | Swap Flutter material/cupertino imports to compat UI packages. (mobile UI; material_ui/cupertino_ui) | mobile UI; material_ui/cupertino_ui | G3 | No | Medium — overlaps any later mobile UI branding work. Depends on G3 validation. |
| 23 | `mobile/horilla_mobile/lib/core/auth/biometric_lock.dart` | modified | Swap Flutter material/cupertino imports to compat UI packages. (mobile UI; material_ui/cupertino_ui) | mobile UI; material_ui/cupertino_ui | G3 | No | Medium — overlaps any later mobile UI branding work. Depends on G3 validation. |
| 24 | `mobile/horilla_mobile/lib/core/router/app_router.dart` | modified | Swap Flutter material/cupertino imports to compat UI packages. (mobile UI; material_ui/cupertino_ui) | mobile UI; material_ui/cupertino_ui | G3 | No | Medium — overlaps any later mobile UI branding work. Depends on G3 validation. |
| 25 | `mobile/horilla_mobile/lib/core/theme/app_theme.dart` | modified | Swap Flutter material/cupertino imports to compat UI packages. (mobile UI; material_ui/cupertino_ui) | mobile UI; material_ui/cupertino_ui | G3 | No | Medium — overlaps any later mobile UI branding work. Depends on G3 validation. |
| 26 | `mobile/horilla_mobile/lib/features/announcements/ui/announcements_screen.dart` | modified | Swap Flutter material/cupertino imports to compat UI packages. (mobile UI; material_ui/cupertino_ui) | mobile UI; material_ui/cupertino_ui | G3 | No | Medium — overlaps any later mobile UI branding work. Depends on G3 validation. |
| 27 | `mobile/horilla_mobile/lib/features/approvals/ui/approvals_screen.dart` | modified | Swap Flutter material/cupertino imports to compat UI packages. (mobile UI; material_ui/cupertino_ui) | mobile UI; material_ui/cupertino_ui | G3 | No | Medium — overlaps any later mobile UI branding work. Depends on G3 validation. |
| 28 | `mobile/horilla_mobile/lib/features/attendance/ui/attendance_screen.dart` | modified | Swap Flutter material/cupertino imports to compat UI packages. (mobile UI; material_ui/cupertino_ui) | mobile UI; material_ui/cupertino_ui | G3 | No | Medium — overlaps any later mobile UI branding work. Depends on G3 validation. |
| 29 | `mobile/horilla_mobile/lib/features/attendance/ui/correction_screen.dart` | modified | Swap Flutter material/cupertino imports to compat UI packages. (mobile UI; material_ui/cupertino_ui) | mobile UI; material_ui/cupertino_ui | G3 | No | Medium — overlaps any later mobile UI branding work. Depends on G3 validation. |
| 30 | `mobile/horilla_mobile/lib/features/auth/ui/sign_in_screen.dart` | modified | Swap Flutter material/cupertino imports to compat UI packages. (mobile UI; material_ui/cupertino_ui) | mobile UI; material_ui/cupertino_ui | G3 | No | Medium — overlaps any later mobile UI branding work. Depends on G3 validation. |
| 31 | `mobile/horilla_mobile/lib/features/employee/ui/directory_screen.dart` | modified | Swap Flutter material/cupertino imports to compat UI packages. (mobile UI; material_ui/cupertino_ui) | mobile UI; material_ui/cupertino_ui | G3 | No | Medium — overlaps any later mobile UI branding work. Depends on G3 validation. |
| 32 | `mobile/horilla_mobile/lib/features/employee/ui/me_screen.dart` | modified | Swap Flutter material/cupertino imports to compat UI packages. (mobile UI; material_ui/cupertino_ui) | mobile UI; material_ui/cupertino_ui | G3 | No | Medium — overlaps any later mobile UI branding work. Depends on G3 validation. |
| 33 | `mobile/horilla_mobile/lib/features/employee/ui/personal_info_screen.dart` | modified | Swap Flutter material/cupertino imports to compat UI packages. (mobile UI; material_ui/cupertino_ui) | mobile UI; material_ui/cupertino_ui | G3 | No | Medium — overlaps any later mobile UI branding work. Depends on G3 validation. |
| 34 | `mobile/horilla_mobile/lib/features/employee/ui/profile_sheet.dart` | modified | Swap Flutter material/cupertino imports to compat UI packages. (mobile UI; material_ui/cupertino_ui) | mobile UI; material_ui/cupertino_ui | G3 | No | Medium — overlaps any later mobile UI branding work. Depends on G3 validation. |
| 35 | `mobile/horilla_mobile/lib/features/facedetection/ui/face_enrolment_screen.dart` | modified | Swap Flutter material/cupertino imports to compat UI packages. (mobile UI; material_ui/cupertino_ui) | mobile UI; material_ui/cupertino_ui | G3 | No | Medium — overlaps any later mobile UI branding work. Depends on G3 validation. |
| 36 | `mobile/horilla_mobile/lib/features/facedetection/ui/face_presence_gate.dart` | modified | Swap Flutter material/cupertino imports to compat UI packages. (mobile UI; material_ui/cupertino_ui) | mobile UI; material_ui/cupertino_ui | G3 | No | Medium — overlaps any later mobile UI branding work. Depends on G3 validation. |
| 37 | `mobile/horilla_mobile/lib/features/home/ui/home_screen.dart` | modified | Swap Flutter material/cupertino imports to compat UI packages. (mobile UI; material_ui/cupertino_ui) | mobile UI; material_ui/cupertino_ui | G3 | No | Medium — overlaps any later mobile UI branding work. Depends on G3 validation. |
| 38 | `mobile/horilla_mobile/lib/features/home/ui/home_sections.dart` | modified | Swap Flutter material/cupertino imports to compat UI packages. (mobile UI; material_ui/cupertino_ui) | mobile UI; material_ui/cupertino_ui | G3 | No | Medium — overlaps any later mobile UI branding work. Depends on G3 validation. |
| 39 | `mobile/horilla_mobile/lib/features/home/ui/punch_card.dart` | modified | Swap Flutter material/cupertino imports to compat UI packages. (mobile UI; material_ui/cupertino_ui) | mobile UI; material_ui/cupertino_ui | G3 | No | Medium — overlaps any later mobile UI branding work. Depends on G3 validation. |
| 40 | `mobile/horilla_mobile/lib/features/leave/ui/leave_allocation_screen.dart` | modified | Swap Flutter material/cupertino imports to compat UI packages. (mobile UI; material_ui/cupertino_ui) | mobile UI; material_ui/cupertino_ui | G3 | No | Medium — overlaps any later mobile UI branding work. Depends on G3 validation. |
| 41 | `mobile/horilla_mobile/lib/features/leave/ui/leave_apply_screen.dart` | modified | Swap Flutter material/cupertino imports to compat UI packages. (mobile UI; material_ui/cupertino_ui) | mobile UI; material_ui/cupertino_ui | G3 | No | Medium — overlaps any later mobile UI branding work. Depends on G3 validation. |
| 42 | `mobile/horilla_mobile/lib/features/leave/ui/leave_screen.dart` | modified | Swap Flutter material/cupertino imports to compat UI packages. (mobile UI; material_ui/cupertino_ui) | mobile UI; material_ui/cupertino_ui | G3 | No | Medium — overlaps any later mobile UI branding work. Depends on G3 validation. |
| 43 | `mobile/horilla_mobile/lib/features/notifications/ui/notifications_screen.dart` | modified | Swap Flutter material/cupertino imports to compat UI packages. (mobile UI; material_ui/cupertino_ui) | mobile UI; material_ui/cupertino_ui | G3 | No | Medium — overlaps any later mobile UI branding work. Depends on G3 validation. |
| 44 | `mobile/horilla_mobile/lib/features/payroll/ui/payslip_detail_screen.dart` | modified | Swap Flutter material/cupertino imports to compat UI packages. (mobile UI; material_ui/cupertino_ui) | mobile UI; material_ui/cupertino_ui | G3 | No | Medium — overlaps any later mobile UI branding work. Depends on G3 validation. |
| 45 | `mobile/horilla_mobile/lib/features/payroll/ui/payslips_screen.dart` | modified | Swap Flutter material/cupertino imports to compat UI packages. (mobile UI; material_ui/cupertino_ui) | mobile UI; material_ui/cupertino_ui | G3 | No | Medium — overlaps any later mobile UI branding work. Depends on G3 validation. |
| 46 | `mobile/horilla_mobile/lib/features/punch/ui/punch_screen.dart` | modified | Swap Flutter material/cupertino imports to compat UI packages. (mobile UI; material_ui/cupertino_ui) | mobile UI; material_ui/cupertino_ui | G3 | No | Medium — overlaps any later mobile UI branding work. Depends on G3 validation. |
| 47 | `mobile/horilla_mobile/lib/features/requests/ui/asset_request_screen.dart` | modified | Swap Flutter material/cupertino imports to compat UI packages. (mobile UI; material_ui/cupertino_ui) | mobile UI; material_ui/cupertino_ui | G3 | No | Medium — overlaps any later mobile UI branding work. Depends on G3 validation. |
| 48 | `mobile/horilla_mobile/lib/features/requests/ui/reimburse_screen.dart` | modified | Swap Flutter material/cupertino imports to compat UI packages. (mobile UI; material_ui/cupertino_ui) | mobile UI; material_ui/cupertino_ui | G3 | No | Medium — overlaps any later mobile UI branding work. Depends on G3 validation. |
| 49 | `mobile/horilla_mobile/lib/features/requests/ui/requests_screen.dart` | modified | Swap Flutter material/cupertino imports to compat UI packages. (mobile UI; material_ui/cupertino_ui) | mobile UI; material_ui/cupertino_ui | G3 | No | Medium — overlaps any later mobile UI branding work. Depends on G3 validation. |
| 50 | `mobile/horilla_mobile/lib/features/requests/ui/shift_request_screen.dart` | modified | Swap Flutter material/cupertino imports to compat UI packages. (mobile UI; material_ui/cupertino_ui) | mobile UI; material_ui/cupertino_ui | G3 | No | Medium — overlaps any later mobile UI branding work. Depends on G3 validation. |
| 51 | `mobile/horilla_mobile/lib/features/shell/ui/app_shell.dart` | modified | Swap Flutter material/cupertino imports to compat UI packages. (mobile UI; material_ui/cupertino_ui) | mobile UI; material_ui/cupertino_ui | G3 | No | Medium — overlaps any later mobile UI branding work. Depends on G3 validation. |
| 52 | `mobile/horilla_mobile/lib/features/team/ui/team_screen.dart` | modified | Swap Flutter material/cupertino imports to compat UI packages. (mobile UI; material_ui/cupertino_ui) | mobile UI; material_ui/cupertino_ui | G3 | No | Medium — overlaps any later mobile UI branding work. Depends on G3 validation. |
| 53 | `mobile/horilla_mobile/lib/main.dart` | modified | Swap Flutter material/cupertino imports to compat UI packages. (mobile UI; material_ui/cupertino_ui) | mobile UI; material_ui/cupertino_ui | G3 | No | Medium — overlaps any later mobile UI branding work. Depends on G3 validation. |
| 54 | `mobile/horilla_mobile/lib/main_preview.dart` | modified | Swap Flutter material/cupertino imports to compat UI packages. (mobile UI; material_ui/cupertino_ui) | mobile UI; material_ui/cupertino_ui | G3 | No | Medium — overlaps any later mobile UI branding work. Depends on G3 validation. |
| 55 | `mobile/horilla_mobile/lib/shared/widgets/app_bottom_nav.dart` | modified | Swap Flutter material/cupertino imports to compat UI packages. (mobile UI; material_ui/cupertino_ui) | mobile UI; material_ui/cupertino_ui | G3 | No | Medium — overlaps any later mobile UI branding work. Depends on G3 validation. |
| 56 | `mobile/horilla_mobile/lib/shared/widgets/app_button.dart` | modified | Swap Flutter material/cupertino imports to compat UI packages. (mobile UI; material_ui/cupertino_ui) | mobile UI; material_ui/cupertino_ui | G3 | No | Medium — overlaps any later mobile UI branding work. Depends on G3 validation. |
| 57 | `mobile/horilla_mobile/lib/shared/widgets/app_card.dart` | modified | Swap Flutter material/cupertino imports to compat UI packages. (mobile UI; material_ui/cupertino_ui) | mobile UI; material_ui/cupertino_ui | G3 | No | Medium — overlaps any later mobile UI branding work. Depends on G3 validation. |
| 58 | `mobile/horilla_mobile/lib/shared/widgets/app_filter_chip.dart` | modified | Swap Flutter material/cupertino imports to compat UI packages. (mobile UI; material_ui/cupertino_ui) | mobile UI; material_ui/cupertino_ui | G3 | No | Medium — overlaps any later mobile UI branding work. Depends on G3 validation. |
| 59 | `mobile/horilla_mobile/lib/shared/widgets/app_inset_field.dart` | modified | Swap Flutter material/cupertino imports to compat UI packages. (mobile UI; material_ui/cupertino_ui) | mobile UI; material_ui/cupertino_ui | G3 | No | Medium — overlaps any later mobile UI branding work. Depends on G3 validation. |
| 60 | `mobile/horilla_mobile/lib/shared/widgets/app_primitives.dart` | modified | Swap Flutter material/cupertino imports to compat UI packages. (mobile UI; material_ui/cupertino_ui) | mobile UI; material_ui/cupertino_ui | G3 | No | Medium — overlaps any later mobile UI branding work. Depends on G3 validation. |
| 61 | `mobile/horilla_mobile/lib/shared/widgets/app_top_bar.dart` | modified | Swap Flutter material/cupertino imports to compat UI packages. (mobile UI; material_ui/cupertino_ui) | mobile UI; material_ui/cupertino_ui | G3 | No | Medium — overlaps any later mobile UI branding work. Depends on G3 validation. |
| 62 | `mobile/horilla_mobile/lib/shared/widgets/error_state_card.dart` | modified | Swap Flutter material/cupertino imports to compat UI packages. (mobile UI; material_ui/cupertino_ui) | mobile UI; material_ui/cupertino_ui | G3 | No | Medium — overlaps any later mobile UI branding work. Depends on G3 validation. |
| 63 | `mobile/horilla_mobile/lib/shared/widgets/hold_to_confirm_button.dart` | modified | Swap Flutter material/cupertino imports to compat UI packages. (mobile UI; material_ui/cupertino_ui) | mobile UI; material_ui/cupertino_ui | G3 | No | Medium — overlaps any later mobile UI branding work. Depends on G3 validation. |
| 64 | `mobile/horilla_mobile/lib/shared/widgets/not_in_this_build_screen.dart` | modified | Swap Flutter material/cupertino imports to compat UI packages. (mobile UI; material_ui/cupertino_ui) | mobile UI; material_ui/cupertino_ui | G3 | No | Medium — overlaps any later mobile UI branding work. Depends on G3 validation. |
| 65 | `mobile/horilla_mobile/lib/shared/widgets/toast.dart` | modified | Swap Flutter material/cupertino imports to compat UI packages. (mobile UI; material_ui/cupertino_ui) | mobile UI; material_ui/cupertino_ui | G3 | No | Medium — overlaps any later mobile UI branding work. Depends on G3 validation. |
| 66 | `mobile/horilla_mobile/pubspec.lock` | modified | Lock new UI packages, transitive upgrades, and Dart/Flutter SDK floor bumps. (pubspec.yaml) | pubspec.yaml | G3 | No | High — SDK floor changed for entire app. Depends on G3 validation. |
| 67 | `mobile/horilla_mobile/pubspec.yaml` | modified | Add cupertino_ui/material_ui direct dependencies. (pubspec.lock; all changed Dart imports) | pubspec.lock; all changed Dart imports | G3 | No | High — dependency policy unresolved. Depends on G3 validation. |
| 68 | `mobile/horilla_mobile/test/accessibility/semantics_test.dart` | modified | Adapt test imports to compat UI packages; duplicate import present in sign-in test. (mobile tests; material_ui/cupertino_ui) | mobile tests; material_ui/cupertino_ui | G3 | No | Medium — mobile validation required. Depends on G3 validation. |
| 69 | `mobile/horilla_mobile/test/accessibility/text_scale_test.dart` | modified | Adapt test imports to compat UI packages; duplicate import present in sign-in test. (mobile tests; material_ui/cupertino_ui) | mobile tests; material_ui/cupertino_ui | G3 | No | Medium — mobile validation required. Depends on G3 validation. |
| 70 | `mobile/horilla_mobile/test/core/auth/biometric_lock_test.dart` | modified | Adapt test imports to compat UI packages; duplicate import present in sign-in test. (mobile tests; material_ui/cupertino_ui) | mobile tests; material_ui/cupertino_ui | G3 | No | Medium — mobile validation required. Depends on G3 validation. |
| 71 | `mobile/horilla_mobile/test/core/router/app_router_test.dart` | modified | Adapt test imports to compat UI packages; duplicate import present in sign-in test. (mobile tests; material_ui/cupertino_ui) | mobile tests; material_ui/cupertino_ui | G3 | No | Medium — mobile validation required. Depends on G3 validation. |
| 72 | `mobile/horilla_mobile/test/core/router/redirect_test.dart` | modified | Adapt test imports to compat UI packages; duplicate import present in sign-in test. (mobile tests; material_ui/cupertino_ui) | mobile tests; material_ui/cupertino_ui | G3 | No | Medium — mobile validation required. Depends on G3 validation. |
| 73 | `mobile/horilla_mobile/test/features/approvals/approvals_screen_test.dart` | modified | Adapt test imports to compat UI packages; duplicate import present in sign-in test. (mobile tests; material_ui/cupertino_ui) | mobile tests; material_ui/cupertino_ui | G3 | No | Medium — mobile validation required. Depends on G3 validation. |
| 74 | `mobile/horilla_mobile/test/features/attendance/attendance_test.dart` | modified | Adapt test imports to compat UI packages; duplicate import present in sign-in test. (mobile tests; material_ui/cupertino_ui) | mobile tests; material_ui/cupertino_ui | G3 | No | Medium — mobile validation required. Depends on G3 validation. |
| 75 | `mobile/horilla_mobile/test/features/home/home_screen_test.dart` | modified | Adapt test imports to compat UI packages; duplicate import present in sign-in test. (mobile tests; material_ui/cupertino_ui) | mobile tests; material_ui/cupertino_ui | G3 | No | Medium — mobile validation required. Depends on G3 validation. |
| 76 | `mobile/horilla_mobile/test/features/leave/leave_screen_test.dart` | modified | Adapt test imports to compat UI packages; duplicate import present in sign-in test. (mobile tests; material_ui/cupertino_ui) | mobile tests; material_ui/cupertino_ui | G3 | No | Medium — mobile validation required. Depends on G3 validation. |
| 77 | `mobile/horilla_mobile/test/features/punch/punch_screen_test.dart` | modified | Adapt test imports to compat UI packages; duplicate import present in sign-in test. (mobile tests; material_ui/cupertino_ui) | mobile tests; material_ui/cupertino_ui | G3 | No | Medium — mobile validation required. Depends on G3 validation. |
| 78 | `mobile/horilla_mobile/test/features/sign_in_screen_test.dart` | modified | Adapt test imports to compat UI packages; duplicate import present in sign-in test. (mobile tests; material_ui/cupertino_ui) | mobile tests; material_ui/cupertino_ui | G3 | No | Medium — mobile validation required. Depends on G3 validation. |
| 79 | `mobile/horilla_mobile/test/features/team/team_screen_test.dart` | modified | Adapt test imports to compat UI packages; duplicate import present in sign-in test. (mobile tests; material_ui/cupertino_ui) | mobile tests; material_ui/cupertino_ui | G3 | No | Medium — mobile validation required. Depends on G3 validation. |
| 80 | `mobile/horilla_mobile/tool/demo_screenshots.dart` | modified | Adapt screenshot tooling imports to compat UI packages. (mobile tooling; material_ui) | mobile tooling; material_ui | G3 | No | Medium — mobile tooling validation required. Depends on G3 validation. |
| 81 | `mobile/horilla_mobile/tool/readme_screenshots.dart` | modified | Adapt screenshot tooling imports to compat UI packages. (mobile tooling; material_ui) | mobile tooling; material_ui | G3 | No | Medium — mobile tooling validation required. Depends on G3 validation. |
| 82 | `mobile/horilla_mobile/devtools_options.yaml` | added | Dart DevTools extension enablement config. (mobile tooling) | mobile tooling | G3 | No | Low — untracked config. Depends on G3 validation. |

---

## 4. Commit plan

### G1 — Phase 4A.3 backend baseline stabilization

**Proposed commit:** `fix(views): make quick-date ranges locale-independent`

**Body:** Stabilize locale-sensitive backend test expectations and staticfiles/source-template distinction; add Phase 4A.3 evidence and Phase 4A.2 cross-reference.

**Files:** the 10 G1 rows in section 3.

**Validation already completed:** 14 affected tests under `id` (exit 0), quick-date module under `id` and `en-us`, locale module suites under `id`, favicon test in-container, and full default suite `3058` tests / `OK (expected failures=1)` / exit 0. `manage.py check` and `makemigrations --check --dry-run` both exit 0. Logs are under `/tmp/opencode/phase4a3/`.

**Order:** Commit first so the green baseline has explicit provenance before Phase 4B begins.

### G2 — Historical QA and architecture documentation

**Proposed commit:** `docs(analysis): preserve backend and phase readiness history`

**Files:** the 9 G2 rows in section 3, including this report. Explicitly excludes `docs/analysis/backend-ci-residual-remediation.md` (G2b).

**Validation:** documentation-only; no executable behavior. Reviewed via `git diff -- docs/analysis/backend-ci-fix.md docs/testing/test-results.md`, untracked file heads, and full report contents.

**Order:** Commit after G1. It records history but does not change the baseline.

### G2b — Residual remediation report with credential-like literal (deferred)

**Proposed commit if approved after redaction:** `docs(analysis): add residual backend remediation evidence`

**Files:** `docs/analysis/backend-ci-residual-remediation.md`.

**Do not commit now.** The report contains a literal `DB_INIT_PASSWORD` value in a command example. It may be a disposable CI-only value, but no owner confirmation is available; commit only after redaction or explicit authorization.

### G3 — Mobile compat UI import migration (deferred)

**Proposed commit if clarified and validated later:** `refactor(mobile): migrate widget imports to compat UI packages`

**Files:** the 62 G3 rows in section 3.

**Do not commit now.** The workstream adds `material_ui: any`/`cupertino_ui: any`, contains duplicate imports in at least `lib/app.dart` and `test/features/sign_in_screen_test.dart`, raises Dart/Flutter floors in `pubspec.lock`, and has no recorded Flutter analyze/test evidence. Staging it would mix an unvalidated dependency/tooling migration into the Phase 4B baseline.

---

## 5. Dependencies and required commit order

1. **G1** — no dependency on G2/G2b/G3; establishes the authoritative green baseline and must be committed first.
2. **G2** — documentation history; depends conceptually on G1 evidence but does not alter code. Commit second.
3. **G2b** — deferred pending redaction/authorization of the credential-like literal.
4. **G3** — deferred; if later approved, keep Dart imports, `pubspec.yaml`, `pubspec.lock`, tooling config, and tests together in one validated commit. Do not split pubspec from imports.
5. **Phase 4B** — starts only after G1/G2 execution is verified; uses a new scoped commit set and leaves G2b/G3 unstaged.

---

## 6. Changes that must remain uncommitted or require clarification

- All 62 G3 mobile entries remain uncommitted. Required clarification: intended package versions (not `any`), duplicate-import cleanup, SDK-floor policy, and Flutter analyze/test evidence.
- `docs/analysis/backend-ci-residual-remediation.md` remains uncommitted pending redaction or explicit owner authorization for the literal `DB_INIT_PASSWORD` value.
- No mobile identity, API product, or health-contract change is included; those depend on a separate ADR A approval and deployed-client inventory.
- No environment-variable alias work is included; ADR-equivalent B3 approval is absent.
- No dependency, Django, Python, PostgreSQL, Docker, migration, schema, or production-data change is included.

---

## 7. Risks of separating related files

- Splitting G1 production resolver from its tests would make the baseline fix historically misleading and could allow later reversion without regression coverage.
- Splitting G2 historical docs from their cross-references would leave stale chronology and commit provenance; G2b is intentionally separated because it is not yet safe to commit.
- Splitting G3 imports from pubspec/lock/test files would create an unbuildable mobile tree; if G3 is ever committed, it must be one validated unit after clarification.

---

## 8. Pre-execution completion gate

| Metric | Value |
|---|---:|
| Logical groups identified | 4 (G1, G2, G2b, G3) |
| Commits proposed for execution | 2 (G1, G2) |
| Planned deferred entries | 63 (G2b + G3) |
| Clear ownership | G1/G2 yes; G2b and G3 unresolved |
| Unresolved conflicts | 0 |
| Broad staging used | No; explicit paths only |

Execution results (hashes, messages, included files, and residual status) are recorded in `docs/analysis/phase-4b-standalone-product-identity.md` after the grouping operation and Phase 4B implementation.

