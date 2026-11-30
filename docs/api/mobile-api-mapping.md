# Mobile API Mapping — HRIS Management

Phase 0 draft, 2026-11-27. Mobile side verified from source; backend side is being cross-checked against Horilla 2.4.0 routes and will be marked with test evidence in Phase 4. Prefix `/api/v1` unless noted. Paths are taken from the Flutter client, so spelling quirks are preserved.

## 1. Transport and authentication contract

| Concern | Client implementation |
|---|---|
| Host | User-entered; normalised in `lib/core/api/host.dart:40-92`; HTTPS default; HTTP only for RFC1918/loopback/link-local/`.local`; default prefilled host `https://hr.demo.horilla.com` (`sign_in_screen.dart:19`) — must be replaced by a neutral/company host for our product |
| Health probe | `GET {host}/health/` unauthenticated (`auth_api.dart:53`) |
| Version probe | `GET {host}/api/v1/auth/login/` to distinguish Horilla 1 from 2 (`auth_api.dart:36,88-94`) |
| Login | `POST {host}/api/v1/auth/login/` (`auth_api.dart:128-131`) |
| Refresh | `POST {host}/api/v1/auth/refresh/` with rotation; new refresh token persisted; failure clears session (`auth_interceptor.dart:123-153`) |
| Logout | Local session/profile clear in `session.dart:165-169`; backend refresh blacklisting exists via upstream `/auth/logout/` — client must be verified to call it or be updated |
| Token storage | `FlutterSecureStorage` key `horilla.session`, JSON `{host, access, refresh}` bound to host (`token_store.dart:55-99`) |
| Retries | GET only, max 3 attempts, `Retry-After` on 429, exponential backoff (`retry_interceptor.dart:14-80`) |
| Errors | `ApiFailure` mapped from Dio exceptions and DRF bodies (`error_interceptor.dart:10-164`, `api_failure.dart:20-119`) |

## 2. Feature → endpoint map

### Employee self-service

| Mobile feature | Endpoint(s) | Notes |
|---|---|---|
| Home aggregate (punch state, hours, capabilities, geofence, announcements, unread, pending approvals) | `GET /mobile/home/` | `home_api.dart:15`; one endpoint drives most of Home |
| Monthly hour account | `GET /attendance/attendance-hour-account/?employee_id&month&year` | `attendance_api.dart:39-45` |
| Attendance activity log | `GET /attendance/my-attendance/?page_size=100` | `attendance_api.dart:46-51` |
| Attendance day detail | `GET /attendance/my-attendance-detailed/{id}/` | `attendance_api.dart:88` |
| Attendance correction submit | `PUT /attendance/attendance-request/{attendanceId}` (no trailing slash) | `attendance_api.dart:108`; 404 body remapped to validation failure |
| Clock in/out | `POST /attendance/clock-in/`, `POST /attendance/clock-out/` with optional lat/long | `punch_controller.dart:103-118`; backend must revalidate timestamp/location |
| Late/early log | `GET /attendance/late-come-early-out-view/` | `attendance_api.dart:139-145`; failure tolerated |
| Leave balances | `GET /leave/available-leave/` | `leave_api.dart:21` |
| My leave requests / create | `GET /leave/user-request/`, `POST` same path | `leave_api.dart:22,43,57` |
| Holidays | `GET /leave/holiday/` | `leave_api.dart:23`, future-only client filter |
| Leave allocation request | `POST /leave/user-allocation-request/` | `leave_api.dart:43` |
| Withdraw leave | `DELETE /leave/user-request/{id}/` | `leave_api.dart:77` |
| Shift requests | `GET /base/shift-requests/`, create via same resource, duplicate check | `requests_api.dart:23`, `request_models.dart:224` |
| Work-type requests | `GET /base/worktype-requests/`, create via same resource | `requests_api.dart:27,131` |
| Asset requests | `GET /asset/asset-requests/`, `POST` same path | `requests_api.dart:30,156` |
| Expense/reimbursement claims | `GET /payroll/reimbusement/` (server misspelling), `POST` same path | `requests_api.dart:32,171`; receipt capture absent in client |
| Payslips | `GET /payroll/payslip/`, `GET /payroll/payslip/{id}` (no trailing slash) | `payroll_api.dart:15,38` |
| Announcements | `GET /base/announcement-view`, `GET /base/announcement-view/{id}`, absolute attachment URLs | `announcements_api.dart:22-69`; one page of 50 only |
| Notifications | `GET /notifications/notifications/list/all`, `POST /notifications/notifications/{id}/`, `POST /notifications/notifications/bulk-read/` | `notifications_api.dart:18-62` |
| Employee directory | `GET /employee/list/employees/?search&page_size=50` | `employee_api.dart:23-27` |
| Own profile work info | `GET /employee/employee-work-information/{id}/` | `employee_api.dart:55`; 403/404 → empty |
| Own personal info read/update | `GET /employee/employees/{id}/`, `PUT` same path (diff-only) | `profile_api.dart:100,114` |
| Face enrolment | `POST {host}/api/facedetection/setup/` (outside `/api/v1`) | `facedetection_api.dart:32-39` |

### Manager self-service

| Mobile feature | Endpoint(s) | Notes |
|---|---|---|
| Direct reports | `GET /employee/employee-work-information/?reporting_manager_id` | `team_api.dart:37` |
| Team attendance today | `GET /attendance/attendance/?date_attendance` | `team_api.dart:52` |
| Team leave this week | `GET /leave/request/?overall_leave=week` | `team_api.dart:53` |
| Leave approval queue | `GET /leave/request/?status=requested` | `approvals_api.dart:44-47` |
| Leave cancellation queue | `GET /leave/request/?status=cancel_requested` | `approvals_api.dart:51-54`; HR 2.2.0 semantics |
| Allocation approvals | `GET /leave/allocation-request/` | `approvals_api.dart:56` |
| Correction approvals | `GET /attendance/attendance-request/` | `approvals_api.dart:61` |
| Shift/work-type approvals | `GET /base/shift-requests/`, `GET /base/worktype-requests/` | `approvals_api.dart:66-71` |
| Reimbursement approvals | `GET /payroll/reimbusement/` | `approvals_api.dart:77` |
| Decide leave | `PUT /leave/{approve|reject}/{id}/` | `approvals_api.dart:156` |
| Decide cancellation | `PUT /leave/cancellation-{approve|reject}/{id}/` | `approvals_api.dart:160` |
| Decide allocation | `PUT /leave/allocation-{approve|reject}/{id}/` | `approvals_api.dart:165` |
| Approve correction | `PUT /attendance/attendance-request-approve/{id}` | `approvals_api.dart:168` (approve-only) |
| Decide shift | `PUT /base/shift-request-approve/{id}`, `POST /base/shift-request-cancel/{id}` | `approvals_api.dart:171-172` |
| Decide work type | `PUT /base/worktype-requests-approve/{id}/`, `PUT /base/worktype-requests-cancel/{id}/` | `approvals_api.dart:194,198` |
| Decide reimbursement | `POST /payroll/reimbusement-approve-reject/{id}` with `status` body | `approvals_api.dart:178-183` |
| Re-read work-type request | `GET /base/worktype-requests/{id}/` | `approvals_api.dart:202`; used after 400 from notification failure |

## 3. Known contract risks to test in Phase 4

1. Backend 2.4.0 evolved after the mobile client's 2.2.0 alignment; every endpoint above must be exercised against a live 2.4.0 server. No compatibility is claimed yet.
2. Mixed pagination shapes: some clients accept bare list or paginated envelope; others request `page_size=50/100`. Contract tests must assert both shapes where the client supports them.
3. Paths without trailing slash (`/attendance/attendance-request/{id}`, `/payroll/payslip/{id}`, `/base/announcement-view`) can trigger DRF redirects; test POST/PUT with `APPEND_SLASH` behaviour.
4. The misspelled `reimbusement` path is upstream behaviour; preserve it for compatibility and document it rather than silently renaming.
5. Mobile approval commit is deferred until a toast expires; if the app is killed the decision is lost. Fix before treating manager approvals as reliable.
6. Face enrolment is outside `/api/v1` and must be protected by the same auth/permission and file-validation rules as other uploads.
7. Client-side geofencing is advisory only; backend validation of GPS and timestamp is mandatory.
8. Missing mobile features from the brief: health module, performance, expense receipt capture, in-app document/PDF viewer, SSO, proactive session expiry, full localization, push notification implementation (only inbox exists). These are tracked as gaps, not silent omissions.

## 4. Evidence status

Backend route comparison and live contract tests: **NOT TESTED** (pending Phase 0 API inventory completion and Phase 4 execution).
