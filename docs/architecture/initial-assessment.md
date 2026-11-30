# Initial Assessment — Horilla foundations for HRIS Management

Phase 0 evidence record. Date: 2026-11-27. All statements below were checked against the actual cloned sources, not README assumptions. File paths are relative to the cloned upstream repositories unless stated otherwise.

## 1. Sources inspected

| Item | Value |
|---|---|
| Backend repository | <https://github.com/horilla/horilla-hr> |
| Backend selected tag | `2.4.0` — commit `6c15617b8297b7a6775daa6c29aefcc48b1eb29f`, 2026-11-10, identical to branch `2.0` HEAD |
| Backend tags available (recent) | 2.0.0, 2.1.0–2.1.8, 2.2.0, 2.3.0, 2.3.1, 2.4.0 |
| Mobile repository | <https://github.com/horilla/horilla-hr-mobile> |
| Mobile selected branch | `master` — commit `ae33dbf70668d2176b3689ea5a0f70f4d062ba96`, 2026-10-28 (merge of `fix/hr-2.2.0-alignment`) |
| Mobile other refs | `1.0.3` (legacy, 2025-08-21), `feat/v2-rewrite` (2026-09-25), tag `v1-legacy`, no release entries on GitHub |
| Licence | Both repositories ship LGPL-2.1 `LICENSE` files; mobile `README.md` states LGPL-2.1; upstream copyright/attribution must be preserved |

Backend release history relevant to the baseline choice: 2.1.4, 2.1.7, 2.1.8, 2.2.0, 2.3.0, 2.3.1 and 2.4.0 all contain security fixes. 2.3.0 explicitly fixes missing authorization checks in 36 views, a sandbox escape in payroll tax formulas and session-row growth. Starting below 2.4.0 would knowingly import fixed vulnerabilities.

## 2. Backend structure (observed)

The backend is a flat Django project rooted at `manage.py`, not the nested `backend/horilla/` + `backend/apps/` layout suggested in the brief. Key facts:

- Django settings package: `horilla/settings/`, main configuration in `horilla/settings/base.py`; `BASE_DIR` is three parents above that file, i.e. the repository root.
- `INSTALLED_APPS` (`horilla/settings/base.py:46-104`) contains Django contrib apps, third-party apps (`notifications`, `mathfilters`, `corsheaders`, `simple_history`, `django_filters`, `widget_tweaks`, `auditlog`, `django_apscheduler`, `axes`, DRF, SimpleJWT + token blacklist, `drf_yasg`) and 30+ Horilla apps: `horilla_auth`, `horilla_theme`, `base`, `employee`, `recruitment`, `leave`, `pms`, `onboarding`, `asset`, `attendance`, `payroll`, `accessibility`, `horilla_audit`, `horilla_widgets`, `horilla_crumbs`, `horilla_documents`, `horilla_views`, `horilla_automations`, `horilla_api`, `biometric`, `helpdesk`, `offboarding`, `horilla_backup`, `project`, `horilla_meet`, `report`, `whatsapp`, `horilla_ldap`, `horilla_dbtemplate`, `horilla_tour`, `master_import`. `horilla_api/__init__.py:1-4` additionally appends `geofencing` and `facedetection` at import time, so they are installed at runtime even though they are absent from the static settings list.
- REST configuration (`base.py:110-173`): default authentication is `horilla_api.authentication.TenantScopedJWTAuthentication`; default permission is `IsAuthenticated`; page size 20; throttle scopes anon/user/login/bulk; SimpleJWT access 60 minutes, refresh 30 days with rotation, blacklisting and `CHECK_REVOKE_TOKEN`.
- Middleware (`base.py:195-219`) includes Horilla company scoping, force password change, two-factor auth, accessibility, method-not-allowed and an SVG security middleware.
- `WHITE_LABELLING` defaults to `False` (`base.py:451`); `base.context_processors.white_labelling_company()` resolves the HQ or user company only when the flag is on (`base/context_processors.py:220-241`).
- Development defaults are insecure and must be overridden in deployment: `DEBUG=True`, `SECRET_KEY="django-insecure-default-key"`, `ALLOWED_HOSTS=["*"]` (`base.py:20-36`).
- Existing Docker assets: `Dockerfile`, `docker-compose.yml`, `docker-compose.prod.yml`, `docker/`, `Makefile`, `.env.dist`, `.gitleaks.toml`, `.trivyignore.yaml`, `.pre-commit-config.yaml`.
- Test infrastructure exists under almost every app (`<app>/tests/`), plus `perm_baseline.json`, `horilla/testkit/` and a repository-wide `python manage.py test` run noted in the 2.4.0 changelog.

### Domain coverage observed directly

- Employee: `employee/models.py` defines `Employee` with `badge_id`, user link, name, profile image, contact/address, DOB, gender, emergency contact, `is_active`, JSON additional info; `EmployeeWorkInformation`, `EmployeeBankDetails`, `EmployeeNote`, `Policy`, `DisciplinaryAction`, etc. There is **no** explicit employee lifecycle status field on `Employee` (only `is_active`), and no employee movement/transfer/promotion model in this app.
- Organization: `base/models.py` has `Company` (`company`, `hq`, address fields, `icon` FileField, date/time format), `Department`, `JobPosition` (FK Department, M2M Company, `headcount`, vacancy helpers), `JobRole` (FK JobPosition), `WorkType`, `EmployeeType`, `EmployeeShift`, `EmployeeShiftSchedule`, `Holidays`, `ShiftRequest`, `WorkTypeRequest`, and company-scoped group assignments. Section, HR Group, Job Level and Grade were **not found** as first-class models; `JobPosition`/`JobRole` are the upstream position/title equivalents.
- Branding/theme: `horilla_theme/models.py` defines `HorillaColorTheme` (10-step primary, dark and secondary palettes, single default) and `CompanyTheme` (company → theme). `Company.icon` is the only uploaded identity asset; there is no dedicated favicon model, no variant generation and no logo-light/dark/login/sidebar/email asset set.

### Branding gap (directly observed)

Favicon markup is duplicated across many templates (`templates/index.html`, `templates/login.html`, `templates/403.html`, `templates/404.html`, `templates/405.html`, `templates/no_perm.html`, password reset templates, onboarding and recruitment templates, and the `horilla_theme` equivalents). Patterns differ (`white_label_company.icon`, `hq_company.icon`, `tracking_company.icon`), only 16x16 and 32x32 plus Apple touch icon are emitted, and `theme-color` is a hardcoded literal (`templates/index.html:24`). `CompanyForm.validate_image()` checks a 5 MB limit and extension list including `.svg` but performs no MIME, dimension or SVG content validation (`base/forms.py:745-761`). This confirms the need for Decision 3 in `docs/architecture/technical-decisions.md`.

## 3. Mobile structure (observed)

- Project root `horilla_mobile/`, with `lib/core`, `lib/shared`, `lib/features`, `l10n.yaml`, `test/`, `tool/`, Android and iOS projects and a web stub (`web/favicon.png`, icons, manifest).
- `pubspec.yaml` declares Dart SDK `^3.9.0` and app version `2.0.0+17`; CI pins Flutter **3.47.5 stable**. 88 Dart files, 32 test files. Riverpod 3 (no code generation), go_router 16 (five tabs via `StatefulShellRoute`), Dio 5 with auth/retry/error interceptors, `flutter_secure_storage`, `local_auth`, geolocator and ML Kit face detection. The backend API prefix is `/api/v1/`, with exceptions: `/health/`, absolute login/refresh probes and `/api/facedetection/setup/`.
- Localization infrastructure exists (`l10n.yaml`, `app_en.arb`) but contains only 21 keys covering sign-in and tab labels; most UI strings are hardcoded in Dart. There is no Indonesian catalogue.
- README explicitly says the app connects to "Horilla HR 2.0 or later", uses defensive parsing and has fallbacks where older servers lack endpoints.
- Master's latest commit follows HR 2.2.0 semantics (cancel-requested leave state, object-level errors, server version). The backend selected for this project is 2.4.0, so live contract verification is mandatory before compatibility can be claimed.
- The screenshot scripts in `tool/` sign in to a demo server for screenshots; the app itself is not a static prototype, but the existence of `main_preview.dart` and `tool/readme_screenshots.dart` means preview/demo data must never be presented as production functionality.

## 4. Environment observed

| Tool | Version / status |
|---|---|
| Git | 2.43.0 |
| Python | 3.12.3 |
| Docker | 29.6.2 (daemon reachable, Ubuntu 24.04 host) |
| Node | 26.5.0 |
| Flutter | **not installed** — Android/iOS build and Flutter tests cannot be executed locally at this time; CI configuration must carry that gate |

## 5. Initial reuse / customize / build classification

| Area | Classification | Notes |
|---|---|---|
| Employee, attendance, leave, payroll, asset, recruitment, onboarding, offboarding, PMS, helpdesk, reports | **Reuse** | Upstream apps exist with models, views, services and tests; extend only for verified gaps. |
| Authentication, JWT, throttling, API docs | **Reuse + harden** | Configure production-safe environment; do not build a second auth system. |
| Company master data | **Extend** | Add branding assets and centralized service; do not duplicate `Company`. |
| Dynamic favicon / theme / multi-logo branding | **Build** | Mandatory first-class feature absent upstream. |
| Section / HR Group / Job Level / Grade hierarchy | **Build after gap confirmation** | Upstream has `JobPosition`/`JobRole` but no Section, HR Group, Job Level or Grade; must preserve upstream org model boundaries. |
| Employee lifecycle status and structured movement workflow with future effective dates | **Build after gap confirmation** | No movement model observed; must avoid overwriting employment data immediately. |
| Indonesian payroll localization | **Build as configurable, effective-dated module** | Only after authoritative rule verification; no hardcoded statutory values. |
| Bahasa Indonesia UI localization | **Build/extend** | Backend gettext catalogs need review; mobile README says English only. |
| Mobile app | **Reuse + extend** | Keep Riverpod/go_router/Dio architecture; add Bahasa Indonesia, branding awareness and verified API contracts. |

## 6. Phase 0 completion status

The detailed inventories are complete:

- `docs/database/current-data-model.md`
- `docs/api/current-api-inventory.md` (plus machine-readable `docs/api/route-inventory.tsv`)
- `docs/security/initial-security-assessment.md`
- `docs/implementation/implementation-roadmap.md`

All are evidence records based on inspected source. The integration strategy in `docs/architecture/technical-decisions.md` is accepted for implementation with its open decisions tracked explicitly. Phase 1 foundation work therefore proceeds, but no Phase 2–6 feature is marked complete without test evidence.
