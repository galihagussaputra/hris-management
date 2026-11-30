# Implementation Roadmap — HRIS Management

Version: Phase 0 draft 2026-11-27; verification addendum 2026-11-30.
Status legend (used throughout this project): **PASS**, **CONDITIONAL PASS**, **FAIL**, **NOT TESTED**.

## Guiding constraints

- Horilla 2.4.0 backend and Horilla mobile `master` (2026-10-28) are the foundations. See `docs/architecture/technical-decisions.md`.
- Upstream module boundaries, migrations and attribution are preserved.
- Every schema change gets a migration; every critical business operation is validated server-side; web and mobile use the same services.
- No feature is "complete" without executed test evidence.

## Phase 0 — Repository discovery and technical audit

| Item | Deliverable | Status |
|---|---|---|
| Verify upstream refs, tags, dates | `docs/architecture/initial-assessment.md` | PASS |
| Verify backend structure, settings, apps | `docs/architecture/initial-assessment.md`, `docs/database/current-data-model.md` | PASS |
| Verify data model and migrations | `docs/database/current-data-model.md` | PASS |
| Verify API surface and auth | `docs/api/current-api-inventory.md`, `docs/api/route-inventory.tsv` | PASS |
| Verify mobile API integration and features | `docs/api/mobile-api-mapping.md` | PASS (source audit; live contract tests deferred to Phase 4) |
| Verify dependencies, licensing, CI, security posture | `docs/security/initial-security-assessment.md` | PASS |
| Record integration strategy | `docs/architecture/technical-decisions.md` | ACCEPTED for implementation; open decisions remain explicit |
| Record phased plan | this document | ACCEPTED for implementation |
| Record test gates and evidence rules | `docs/testing/test-strategy.md`, `docs/testing/test-results.md` | PASS for Phase 0 evidence; later gates pending |

Exit criterion met: all Phase 0 documents were written from inspected source, not assumptions. Documented gaps are carried forward as explicit Phase 2–4 work, not silently omitted. Phase 1 foundation work (vendor copy, provenance, compose skeleton) started only after the audit was recorded.

## Phase 1 — Repository foundation

1. Initialize the Git monorepo at the project root; commit vendored Horilla 2.4.0 under `backend/` and Horilla mobile `master` under `mobile/horilla_mobile/` with a provenance record (`UPSTREAM.md`).
2. Add first-party directory skeleton without touching upstream app code.
3. Add `.gitignore`, `.env.example`, root `README.md`, licence notices.
4. Add Docker Compose development stack: backend, PostgreSQL, Redis, scheduler, nginx; health checks, named volumes, environment overrides, migrations on startup via documented command.
5. Configure environment-specific settings: production-safe `DEBUG`, `SECRET_KEY`, `ALLOWED_HOSTS`, CORS/CSRF origins, HTTPS headers, rate limits, default timezone `Asia/Jakarta` and default language Bahasa Indonesia.
6. Verify: backend starts, `manage.py check`, migrations apply on a clean database, baseline test suite passes, no unexplained dependency conflicts, mobile dependencies resolve if Flutter is available.

Acceptance evidence: command transcripts recorded in `docs/testing/test-results.md`. If Flutter is unavailable, the mobile dependency gate is **NOT TESTED** with the blocker recorded.

## Phase 2 — Branding and design system

1. First-party `hris_branding` app: extend `base.Company` / `horilla_theme.CompanyTheme` with a one-to-one branding configuration and versioned `BrandingAsset` rows; never duplicate a configuration record per page.
2. Admin UI at **Settings → Company Branding** with fields from the brief and preview before save.
3. Centralized branding service + context processor + shared template include; replace duplicated favicon markup on login and authenticated pages.
4. Favicon pipeline: safe upload validation (extension, MIME, size, dimensions, SVG sanitization), generated 16/32/48 PNG, Apple touch icon, ICO output, dynamic theme color, cache-busted URLs, reset-to-default.
5. Cache invalidation on branding save/reset and after restart.
6. Localization: Bahasa Indonesia default, English available; language selector; localized dates, numbers and currency rules kept out of business logic.
7. Design-system tokens for professional enterprise light/dark UI in web and mobile.

Acceptance evidence: integration tests for upload validation, preview/save/reset, login + authenticated page rendering, cache busting, reload/logout/login/restart, permissions on branding settings; visual regression or documented manual walkthrough for themes.

## Phase 3 — Core HRMS

Order prioritized by business-logic correctness:

1. Employee identity and lifecycle: immutable unique employee identifier, lifecycle statuses, sensitive-field controls, history.
2. Organization structure: Section/Group/Job Level/Grade/Position, effective-dated assignments, hierarchy validation, heads/reporting managers separated from org units, org chart.
3. Employee movement: full draft → submitted → manager → HR → final approval → scheduled → effective → completed workflow; future-dated effective changes applied by scheduler; previous/new values, documents, rejection, cancellation, resubmission and audit trail.
4. Attendance: reuse Horilla; verify clock-in/out, shift, holiday, overtime and correction logic; backend validation of any mobile GPS/timestamp/face data; geofencing rules.
5. Leave: reuse Horilla; verify balance transactionality, overlap prevention, half-day/multi-day and cancellation-request flow.
6. Payroll: reuse Horilla engine; add verified, effective-dated Indonesian rules module and tests; no invented rates.
7. Asset, recruitment/onboarding, offboarding, performance: validate upstream behaviour against the brief and build only missing pieces.

Each item: identify gap → migration → service + server validation → tests → documentation update.

## Phase 4 — API and mobile

1. Complete `docs/api/api-inventory.md` and `mobile-api-mapping.md` with tested request/response contracts.
2. Contract-test every mobile feature listed in the brief against the live backend.
3. Add mobile features genuinely missing upstream (localization, branding-aware login/server URL, any missing self-service/manager screens) while preserving Flutter architecture.
4. Verify auth/refresh/logout/session expiry, permissions, approval workflows, GPS permissions, biometric, pagination, loading/empty/error/retry states.
5. Android APK/AAB and iOS build configuration verified in CI; local status recorded honestly if Flutter is unavailable.

## Phase 5 — Security and QA

1. Run backend model/service/API/permission/workflow/integrity/file-access tests.
2. Run Dart analyzer, unit, widget, repository, auth and navigation tests.
3. Run API contract and 15-scenario end-to-end suite from the brief.
4. Security checks: dependency scanning, secret scanning, targeted tests for employee/salary/bank/document isolation, manager boundaries, horizontal privilege escalation and approval authorization.
5. Fix critical/high findings; regression test; record results in `docs/testing/regression-report.md`.

## Phase 6 — Production readiness

1. Production compose + nginx TLS, secure headers, login rate limiting, non-root container, bounded published ports.
2. Backup/restore for database and media; restore procedure tested and documented.
3. Logging, monitoring, health checks, disaster recovery and operations guides.
4. Fill the quality-gate table in the final report; never report CONDITIONAL PASS as PASS.

## Phase execution status (2026-11-30)

| Phase | Status | Evidence / deviation |
|---|---|---|
| Phase 0 — discovery | PASS | All audit documents complete; see `docs/testing/test-results.md` F-01…F-10 |
| Phase 1 — foundation | PASS | Repository, Compose syntax, deps, system check and migration drift verified; 2026-11-30 clean-container startup, 329 migrations and health/readiness verified (B-03, F-10). Two runtime defects found and fixed: release tasks were skipped in web, and the scheduler started before migrations with an inherited web-only healthcheck. |
| Phase 2 — branding | PARTIAL — core branding + runtime PASS, design tokens and browser walkthrough NOT TESTED | `hris_branding` app, safe pipeline, centralized template include, admin/Settings UI, reset and **19 tests PASS** (B-04). Runtime checks B-06/B-07 verified the API, login head, cache-busted variants and restart persistence; a protected-media gap for generated assets was found and fixed (logged in `UPSTREAM.md`). Instead of a separate `BrandingAsset` table, generated variants are versioned fields on `BrandingProfile` with a monotonic `version` column; this keeps one configuration row and still cache-busts every URL. Design-system token work (item 7) and full browser reload/logout/login/restart walkthrough (A-03) remain open. |
| Phase 3 — Core HRMS | NOT STARTED (discovery complete, awaiting approval) | No first-party HR workflow apps yet. Employee/identity/org/movement gap analysis is recorded in `docs/database/employee-model-audit.md`; no Phase 3 application code has been changed. |
| Phase 4 — API and mobile | NOT STARTED | Mobile toolchain unavailable locally; contract tests pending |
| Phase 5 — Security and QA | NOT STARTED | Upstream API suite PASS (B-01); targeted isolation suite pending |
| Phase 6 — Production readiness | PARTIAL — backup drill PASS | Compose dev/prod syntax PASS (F-08/F-10); backup/restore drill PASS (A-04); production overlay runtime, TLS, monitoring and dependency/security scans pending (A-05) |

### Runtime verification addendum (2026-11-30)

- Full dev stack: `web`, `scheduler`, `db`, `redis` all up; `db`/`redis`/`web` healthy, scheduler running with its inherited web healthcheck disabled (it is not an HTTP service).
- `HORILLA_SKIP_RELEASE_TASKS=1` in the shared `.env` originally skipped migrations; both Compose files now override it to `0` for **web only**. Scheduler waits for `web: service_healthy` to avoid `UndefinedTable` races on a clean database.
- Branding runtime: public config API, login head, generated variants, version bump and restart persistence verified (B-06/B-07). Generated assets under `/media/hris_branding/` were initially blocked by upstream protected media; a narrow public prefix was added and logged in `UPSTREAM.md`, with regression tests.
- Backup/restore drill on scratch database and scratch media volume passed (A-04); the reproducible script is `scripts/backup_restore_drill.sh`.
- Product naming: product-facing documents lead with **HRIS Management**; upstream names remain only in attribution, provenance and technical baseline evidence. Upstream licences, notices and modification log are untouched.
- Git synchronization: local `master` renamed to `main` without history changes; `origin` set to `https://github.com/galihagussaputra/hris-management.git`; empty remote verified before `git push -u origin main`; both foundation commits (`f4662d10`, `bf416ffb`) present remotely and `main` tracks `origin/main`. Permanent feature-level commit rules are in `docs/development/git-workflow.md`.

## Current blockers / risks

- Flutter SDK is absent in the local environment: mobile analyzer/tests/builds are blocked locally and must run in CI or an environment with Flutter 3.47+.
- Indonesian statutory payroll rates and formulas require authoritative verification before coding; this is a deliberate gate, not an omission.
- Upstream 2.4.0 changed security behaviour in several releases; any future upgrade must re-run the full Phase 0 audit and contract tests.
