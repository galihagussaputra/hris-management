# Test Strategy — HRIS Management

Status: Phase 0 draft, 2026-11-27.
Scope: automated evidence for every quality gate. Tests are written alongside each implementation task; a feature without executed test evidence is not marked complete.

## 1. Test layers

### Backend (Django / DRF)

Run from `backend/`:

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
python manage.py test hris_branding horilla_api base employee attendance leave payroll
```

Required categories:

- **Model tests**: constraints, unique identifiers, effective-dated records, soft deletion, historical assignments, hierarchy validation.
- **Service tests**: business rules independent of HTTP; leave balance transactionality, movement scheduling, payroll calculation boundaries, branding asset generation and cache invalidation.
- **API tests**: every mobile-facing endpoint's request/response contract, status codes, error shape, pagination, filtering and search.
- **Permission tests**: role matrix from `docs/security/permission-matrix.md`, Employee vs Manager vs HR vs Payroll/Asset admin boundaries, company scoping, horizontal privilege escalation.
- **Workflow tests**: employee movement state machine, leave cancellation/resubmission, approvals, offboarding, onboarding.
- **Database integrity tests**: migration apply/reverse where safe, FK/unique constraints, concurrent balance updates.
- **File access tests**: uploaded document and branding asset authorization, SVG sanitization, MIME/extension/dimension/size validation.
- **Security tests**: salary/bank/document isolation, manager report boundaries, approval authorization, export redaction, rate-limit behaviour on login.

### Mobile (Flutter / Dart)

Run from `mobile/horilla_mobile/`:

```bash
flutter pub get
dart format --output=none --set-exit-if-changed lib test tool
flutter analyze
flutter test
```

Required categories: unit tests (parsers, repositories, token handling), widget tests (loading/empty/error/retry states, localization), repository/API integration tests against a test backend, authentication/refresh/logout/session-expiry tests, navigation tests and accessibility checks.

Local blocker at Phase 0: Flutter SDK is not installed; these commands are **NOT TESTED** locally and must run in CI with Flutter 3.47+ before the mobile quality gate can pass.

### API contract tests

A single shared contract suite in `backend/` exercises REST endpoints with the exact payloads the Flutter client sends. It is the authority for `docs/api/api-contract.md` and `docs/api/mobile-api-mapping.md`. Any upstream endpoint change requires re-running it.

### End-to-end scenarios

The 15 cross-platform scenarios in the brief are tracked in `docs/testing/test-results.md` with IDs `E2E-01` … `E2E-15`. Each records: precondition, steps, expected result, actual result, evidence (command/log/screenshot), status and owner. Automation is preferred; a documented manual walkthrough is acceptable only with reproducible evidence and is still recorded as CONDITIONAL PASS until automated.

## 2. Quality-gate evidence rules

| Gate | Evidence required |
|---|---|
| Architecture | Approved, versioned docs; no unexplained deviation from `technical-decisions.md` |
| Database | Clean migration + `makemigrations --check`, integrity tests |
| Business logic | Workflow/service tests with expected state transitions |
| API | Contract test run output for every mapped mobile endpoint |
| Mobile | `flutter analyze`, `flutter test`, Android APK/AAB and iOS build logs |
| Authorization | Permission/isolation test run output |
| Security | Scan output plus resolved critical/high findings |
| Branding | Favicon/logo integration tests and documented UI walkthrough |
| Localization | Indonesian and English UI/key parity checks |
| Docker | Reproducible `docker compose up` from clean state |
| Backup | Restore drill on a scratch database/media volume |
| Documentation | Deployment guide reviewed against the actual environment |

Statuses are exactly PASS, CONDITIONAL PASS, FAIL, NOT TESTED. CONDITIONAL PASS is never reported as PASS.

## 3. Regression policy

Before each phase is closed: run the full backend suite, mobile analyzer/tests (where available), contract suite and prior E2E scenarios. Record results in `docs/testing/regression-report.md`. Any failing test blocks promotion; tests are never skipped, weakened or deleted to obtain a pass.
