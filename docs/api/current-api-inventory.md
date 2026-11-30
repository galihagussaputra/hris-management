# Current API Inventory — HRIS Management (Horilla HRMS 2.4.0 baseline)

Phase 0 evidence record, 2026-11-27; updated 2026-11-30 with the first-party branding route. Source: vendored backend at tag `2.4.0` (`backend/`). This documents the **upstream baseline**, not a new HRIS Management contract, except where a first-party addition is explicitly marked. Every route listed was verified from Django's URL resolver or the named source file; no README assumption is used. A machine-readable resolver dump is in [`route-inventory.tsv`](route-inventory.tsv).

## 1. Versioning and mount points

| Item | Fact | Evidence |
|---|---|---|
| Declared API version | `API_VERSION = 1`; `__version__ = "2.4.0"` | `backend/horilla/__version__.py:8,16` |
| Canonical prefix | `/api/v1/` | `backend/horilla_api/apps.py:34-36` |
| Compatibility alias | `/api/` (deprecated; retained for existing clients) | `backend/horilla_api/apps.py:22-39` |
| Resource routes per prefix | 340 (339 upstream + 1 first-party `branding/config/`, canonical only) | URL resolver dump, 2026-11-30 |
| Documentation routes per prefix | 4 (`swagger<format>/`, `swagger/`, `redoc/`, `docs/`) | `backend/horilla_api/urls.py:26-37` |
| Resolver total in dump | 696 lines = 344 under `/api/v1/` + 352 under `/api/` | `docs/api/route-inventory.tsv` |
| Unversioned-only routes | 9 `facedetection/` and `geofencing/` routes under `/api/` **only** | resolver dump; `backend/horilla_api/__init__.py:1-4` adds those apps at runtime |

New integrations must use `/api/v1/`. The mobile client already does for most calls, but deliberately uses absolute `{host}/api/facedetection/setup/` for face enrolment; keep that exception until a versioned replacement is implemented and tested.

## 2. Domain inventory (canonical `/api/v1/`)

Counts are URL patterns, not HTTP methods. The same pattern is duplicated under `/api/`.

| Area | Routes | Representative paths |
|---|---:|---|
| `auth` | 4 | `auth/login/`, `auth/refresh/`, `auth/logout/`, `auth/reset-password/` |
| `asset` | 8 | `asset/^asset-categories/(?P<pk>\d+)?$`, `asset/^assets/(?P<pk>\d+)?$`, `asset/asset-approve/<int:pk>` |
| `attendance` | 26 | `attendance/clock-in/`, `attendance/clock-out/`, `attendance/attendance/`, `attendance/attendance-request/`, `attendance/my-attendance/`, `attendance/attendance-hour-account/` |
| `base` | 57 | `base/companies/`, `base/departments/`, `base/job-positions/`, `base/job-roles/`, `base/shift-requests/`, `base/worktype-requests/`, `base/capabilities/`, `base/announcement-view` |
| `branding` (first-party) | 1 | `branding/config/` — public UI configuration, no authentication required |
| `employee` | 26 | `employee/employees/<int:pk>/`, `employee/list/employees/`, `employee/employee-work-information/`, `employee/employee-bank-details/<int:pk>/`, `employee/documents/` |
| `helpdesk` | 22 | `helpdesk/ticket/`, `helpdesk/claim-request/`, `helpdesk/faq/`, `helpdesk/department-manager/` |
| `leave` | 32 | `leave/available-leave/`, `leave/user-request/`, `leave/request/`, `leave/allocation-request/`, `leave/approve/<int:pk>/`, `leave/cancellation-approve/<int:pk>/` |
| `mobile` | 1 | `mobile/home/` |
| `notifications` | 5 | `notifications/notifications/list/<str:type>`, `notifications/notifications/bulk-read/` |
| `offboarding` | 23 | `offboarding/offboarding/`, `offboarding/offboarding-employee/`, `offboarding/resignation-letter/`, `offboarding/employee-task/` |
| `onboarding` | 18 | `onboarding/onboarding-stage/`, `onboarding/candidate-stage/`, `onboarding/candidate-task/`, `onboarding/onboarding-portal/` |
| `payroll` | 17 | `payroll/contract/`, `payroll/payslip/`, `payroll/payslip-download/<int:id>`, `payroll/reimbusement/` (upstream spelling), `payroll/tax-bracket/` |
| `pms` | 49 | `pms/objective/`, `pms/key-result/`, `pms/employee-objective/`, `pms/feedback/`, `pms/anonymous-feedback/`, `pms/meetings/` |
| `project` | 12 | `project/project/`, `project/task/`, `project/timesheet/` |
| `recruitment` | 39 | `recruitment/recruitment/`, `recruitment/candidate/`, `recruitment/stage/`, `recruitment/interview-schedule/`, `recruitment/candidate-document/` |
| **Total resource routes** | **340** | 339 upstream + 1 first-party branding; plus 4 documentation routes |

Most domain groups expose paired collection/detail routes with implementations split across `get`, `post`, `put` and `delete` methods in one `APIView` class (for example `AssetCategoryAPIView` in `backend/horilla_api/api_views/asset/views.py:71` handles all four at `:83,96,104,113`). Approval actions are separate paths such as `leave/approve/<pk>/`, `attendance/attendance-request-approve/<pk>`, `base/shift-request-approve/<pk>` and `payroll/reimbusement-approve-reject/<pk>`.

The complete route-by-route list, including every PMS/recruitment/offboarding permutation and callback module, is `docs/api/route-inventory.tsv`. Regenerate it from `backend/` with:

```bash
python - <<'PY'
import os, django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "horilla.settings")
django.setup()
from django.urls import get_resolver
def walk(r, prefix=""):
    for p in r.url_patterns:
        route = prefix + str(p.pattern)
        if hasattr(p, "url_patterns"):
            yield from walk(p, route)
        else:
            cb = getattr(p, "callback", None)
            callback = getattr(cb, "__module__", "") + "." + getattr(cb, "__name__", "")
            yield route, getattr(p, "name", "") or "", callback
for route, name, callback in sorted(walk(get_resolver())):
    if route.startswith("api/"):
        print(f"{route}\t{name}\t{callback}")
PY
```

## 3. Operational endpoints used by clients

Defined in `backend/horilla/urls.py`, **outside** the API prefix:

| Endpoint | Method / access | Purpose |
|---|---|---|
| `/health/` | GET, anonymous | Liveness probe; returns `status`, `product`, `api=API_VERSION`, deliberately not the release string (`:38-57`, `:163`) |
| `/ready/` | GET | Readiness: database, optional Redis cache and scheduler checks (`:60-116`, `:164`) |
| `/metrics/` | GET, authenticated staff only; nginx denies externally | Prometheus metrics (`:119-134`, `:165`; `docker/nginx.conf:93-99`) |

## 4. Authentication and token contract

Configuration in `backend/horilla/settings/base.py:110-173`:

- Only default DRF authentication class: `horilla_api.authentication.TenantScopedJWTAuthentication`. It sets the company `ContextVar` at token resolution time and refuses non-superusers with no resolvable company (`backend/horilla_api/authentication.py:99-118`). This is manager-level queryset scoping; upstream code documents that `_base_manager`, `entire()` and raw SQL can bypass it (`:27-31`).
- Default permission: `IsAuthenticated`; page size 20; `DjangoFilterBackend`.
- Throttles: `AnonRateThrottle`, `UserRateThrottle`, `ScopedRateThrottle`; rates `anon=60/min`, `user=600/min`, `login=12/min`, `bulk=6/min`, all env-overridable. Throttles are disabled when `test` is in `sys.argv` (`:707-710`). No routed view currently declares `throttle_scope = "bulk"`; login, password reset, refresh and logout declare `login`.
- SimpleJWT: access 60 minutes, refresh 30 days, `ROTATE_REFRESH_TOKENS=True`, `BLACKLIST_AFTER_ROTATION=True`, `CHECK_REVOKE_TOKEN=True`.

Auth endpoints (`backend/horilla_api/api_views/auth/views.py`):

| Endpoint | Behaviour |
|---|---|
| `POST /api/v1/auth/login/` | `AllowAny`, `login` throttle. Calls `authenticate(request, ...)` so django-axes counts failures. Success response: `employee`, `access`, `refresh`, `capabilities`, `face_detection`, `face_detection_image`, `geo_fencing`, `company_id` (`:79-132`). Failure: 400 missing fields, 401 invalid credentials, 429 when axes reports lockout (`:139-154`). |
| `POST /api/v1/auth/refresh/` | SimpleJWT refresh with `RevocationAwareTokenRefreshSerializer`; rejects refresh tokens whose password hash claim no longer matches (`:187-245`). Returns a rotated refresh token; clients must persist it. |
| `POST /api/v1/auth/logout/` | SimpleJWT `TokenBlacklistView`; blacklists the refresh token but **does not instantly revoke already-issued access tokens** (`:248-259`). |
| `GET, POST /api/v1/auth/reset-password/` | Authenticated, `login` throttle; validates old password, new/confirm minimum length 8 and Django password validators (`:157-184`, `api_serializers/auth/serializers.py:27-50`). |

django-axes: 5 failures / 30 minutes, lockout key `(username, ip_address)`, trusted-proxy callable `horilla.client_ip.client_ip` (`base.py:645-664`).

## 5. Authorization and data isolation

- 246 routed view classes declare `permission_classes = [IsAuthenticated]`; one declares `[AllowAny]` (login); one payslip PDF view adds `SessionAuthentication` (`api_views/payroll/views.py:492-493`). Classes with no explicit declaration inherit the global `IsAuthenticated`.
- Method decorators are the second layer: 159 `@permission_required`, 24 `@manager_or_owner_permission_required`, 20 `@manager_permission_required`, 10 `@approver_permission_required`, 4 `@check_approval_status` uses under `horilla_api/api_views/`. Definitions are in `backend/horilla_api/api_decorators/base/decorators.py:18-260`; approver decorator explicitly denies self-approval at `:192-196`.
- `permission_based_queryset()` gives permission holders the full queryset, managers self + direct reports, and others only their own employee row (`backend/horilla_api/api_methods/base/methods.py:48-86`).
- Employee self-edit uses an allowlist serializer (`EmployeeSelfSerializer`, `api_serializers/employee/serializers.py:80-116`) and is gated by `ProfileEditFeature.is_enabled` (`api_views/employee/views.py:215-227`).
- Capabilities (`GET /api/v1/base/capabilities/`, also embedded in login) are **UI hints only**; their docstring forbids using them as an authorization decision (`api_methods/base/capabilities.py:18-20`).
- Company scoping is implemented for token requests but is manager-level only; per-view queryset filters remain necessary for high-risk data.

## 6. Mobile-specific surface

- `GET /api/v1/mobile/home/` (`MobileHomeAPIView`, `api_views/mobile/views.py:239-278`) returns `employee`, `capabilities`, `punch`, `geofence`, `today` (worked/break/overtime), `on_leave_today`, `announcement`, `unread_notifications`, `pending_approvals`.
- Capabilities payload: `version`, `role` (`hrexec`/`manager`/`employee`), seven permission booleans and a `features` map from `apps.is_installed(...)` (`api_methods/base/capabilities.py:28-44,75-93`).
- Geofence configuration is returned by home; enforcement is server-side on punch endpoints via `geofence_denial()` (`api_views/attendance/views.py:63-117`), which fails closed with 503 when the check errors.
- There are **no** other `/mobile/` REST routes. All other mobile screens call generic domain endpoints inventoried above and in [`mobile-api-mapping.md`](mobile-api-mapping.md).
- Unversioned `/api/facedetection/setup/` and `/api/geofencing/*` are added by `horilla_api/__init__.py:1-4` outside `horilla_api.urls`; face enrolment uses multipart upload on the former.

## 7. Documentation generation

- `drf_yasg` (not `drf-spectacular`) provides `swagger/`, `redoc/`, `docs/` and `swagger.json`. Schema is public only when `DEBUG=True`; otherwise `IsAdminUser` (`api_urls/../urls.py:19-22`).
- Bearer token security definition is configured in `apps.py:49-80`; `document_api()` adds common 400/401/403 responses and pagination parameters (`backend/horilla_api/docs.py:58-103`).
- Base settings also define a Basic security definition, but Basic auth is **not** an accepted DRF authentication class; a `RejectBasicAuthentication` helper exists but is not wired (agent audit §2/§10). Do not advertise Basic auth.

## 8. Gaps and risks to close in this project

1. `/api/` alias is deprecated but still live; do not build new clients on it.
2. Face detection and geofencing endpoints are only unversioned; add versioned equivalents or document the exception in the API contract.
3. Logout leaves access tokens valid until expiry; consider a short access lifetime or token-version revocation in the deployment design, and test mobile logout accordingly.
4. No API-level audit logging; writes are logged only if the underlying model is globally registered (`horilla_audit/registry.py:39-65`).
5. CORS origins are not configured upstream; must be set explicitly in our environment settings.
6. `bulk` throttle scope is configured but unused; apply it to destructive/bulk endpoints.
7. Mixed trailing-slash conventions and the misspelled `reimbusement` path are upstream behaviour; preserve for compatibility and cover with contract tests.
8. API contract compatibility between mobile master (2.2.0 alignment) and backend 2.4.0 remains **NOT TESTED** until Phase 4 contract tests run.

## 9. Test evidence status

- Route inventory: **PASS** — resolver dump originally produced 695 rows on 2026-11-27; regenerated on 2026-11-30 to **696 rows** after adding the first-party `api/v1/branding/config/` route; see `docs/api/route-inventory.tsv`.
- Source-based auth/permission review: **PASS** — 28 upstream API test files / 150 test methods inventoried; execution result (150 tests, `OK`) recorded in `docs/testing/test-results.md`.
- Live mobile/backend contract tests: **NOT TESTED** (Phase 4 gate).

## 10. Runtime verification of the first-party branding route (2026-11-30)

`GET /api/v1/branding/config/` is the only first-party addition to the baseline inventory and was exercised against the running Docker stack, not just the test client:

| Check | Result |
|---|---|
| Anonymous `GET /api/v1/branding/config/` | HTTP 200; flat payload with `application_name`, `company_name`, six asset URLs, `theme_color`, `version` (`backend/hris_branding/serializers.py:8-23`) |
| Default profile | `application_name="HRIS Management"`, `theme_color="#0d6efd"`, static fallback favicon URLs, `version=1` |
| After saving a custom default profile | Custom name and `#123abc` returned; generated `/media/hris_branding/...?v=1` URLs |
| After theme change to `#456def` | `version=2`; all asset URLs changed to `?v=2` (cache invalidation) |
| After `docker compose restart web` | Payload unchanged, confirming database/media persistence |
| Generated asset request (anonymous) | HTTP 200 `image/png` after the narrow `hris_branding/` public-media prefix fix; hidden `.generated_secret_key` still HTTP 404 |

Contract test evidence: `docs/testing/test-results.md` B-04/B-06/B-07. This does **not** replace the Phase 4 mobile contract gate, which remains **NOT TESTED**.
