# Phase 3C — Employee Management Design

Status: implementation design, 2026-12-04. Follows the employee audit in
`docs/database/employee-model-audit.md` and Phase 3A/3B organization structure.

## 1. Scope

Phase 3C delivers Employee Management as eight independently testable features:

| Feature | Name | Responsibility |
|---|---|---|
| A | Master / identity | Immutable unique employee identifier, generation, backfill, immutability guard |
| B | Personal / contact | Validation for personal and emergency-contact data |
| C | Employment | Validation for employment attributes held on `EmployeeWorkInformation` |
| D | Organizational assignment | Effective-dated assignment to Section/Group/JobTitle/JobLevel/Grade, company and hierarchy validation |
| E | Reporting | Effective-dated reporting manager, self/circular/company validation |
| F | Lifecycle | Effective-dated employment status state machine with `is_active` projection and login sync |
| G | Documents | Employee document metadata, file type/size validation, access policy |
| H | API / UI / navigation / permissions | Additive first-party API, settings screens, permission policy |

Out of scope (explicitly): Employee Movement workflow, Attendance, Leave,
Payroll, Recruitment, Asset and Performance. Upstream modules are not modified.

## 2. App boundary

A new first-party app, `hris_employee`, is registered from
`horilla/settings/hris_management.py` after the upstream apps. It links to
upstream `employee.Employee`, `employee.EmployeeWorkInformation`,
`horilla_documents.Document` and the Phase 3A/3B `hris_organization` models with
OneToOne/FK references. No upstream model, migration, serializer or view is
replaced. Upstream fields stay the compatibility projection; first-party
records are the effective-dated history.

Business rules live in `hris_employee/services.py`. Forms and serializers call
those services, so the web and API cannot diverge. Critical writes use
`transaction.atomic()` plus `select_for_update()` on the employee row.

## 3. Model decisions

| Model | Key | Purpose | Delete policy |
|---|---|---|---|
| `EmployeeIdentity` | one-to-one `employee`; unique immutable `employee_code` | Feature A | CASCADE with employee; code never regenerated |
| `EmployeeLifecycleStatus` | FK `employee` | Feature F effective status history | PROTECT |
| `EmployeeOrgAssignment` | FK `employee`; nullable Section/Group/JobTitle/JobLevel/Grade | Feature D effective assignment history | PROTECT |
| `EmployeeReportingAssignment` | FK `employee`, FK `manager` | Feature E effective reporting history | PROTECT |
| `EmployeeDocumentMetadata` | one-to-one `Document` | Feature G sensitivity/checksum/category | PROTECT |

`employee_code` format is `EMP-` plus the zero-padded employee primary key
(`EMP-000123`). The primary key already gives uniqueness and stability; the
prefix keeps the namespace distinct from editable `badge_id`.

Lifecycle statuses: `draft`, `active`, `probation`, `on_leave`, `notice`,
`resigned`, `terminated`. Allowed transitions are declared in one map in the
service. `is_active` remains the compatibility projection (`active`,
`probation`, `on_leave`, `notice` are login-capable; the others are not) and
`Employee.sync_login_access()` is called after a transition. History rows are
never overwritten or deleted.

Organization assignment preserves `PositionTitleMapping` cardinality: one
Position maps to at most one JobTitle. If a position has a mapping, the
assignment must use that title (or derive it); a conflicting title is rejected.
Hierarchy consistency is enforced (`Group.section`, `JobTitle.group`) and every
node must be active and in the same company for new assignments. Existing
archived references remain readable, following the Phase 3B pattern.

Reporting rejects self-management and cycles. The upstream
`EmployeeWorkInformation.reporting_manager_id` is updated as a projection while
the first-party record keeps history.

## 4. API surface (additive)

All routes are under `/api/v1/employee-management/` and require authentication.
They mirror upstream object-level checks (owner, reporting manager, or the
matching `employee.*` permission) and add first-party permissions for the new
models.

| Route | Methods | Purpose |
|---|---|---|
| `employees/<pk>/identity/` | GET | Read immutable identity |
| `employees/<pk>/personal/` | GET, PATCH | Read/validate personal and contact fields |
| `employees/<pk>/employment/` | GET, PATCH | Read/validate `EmployeeWorkInformation` |
| `employees/<pk>/organization-assignment/` | GET, POST | List/create effective org assignments |
| `employees/<pk>/reporting-manager/` | GET, POST | List/set effective reporting manager |
| `employees/<pk>/lifecycle/` | GET, POST | List/transition lifecycle status |
| `employees/<pk>/documents/` | GET, POST | List/register employee documents with validation |

Existing `/api/v1/employee/...` routes, including the mobile-facing contracts,
are unchanged. New fields are additive.

## 5. UI / navigation

A Settings → **Employee Management** section (registered from
`hris_employee.sidebar`) exposes read/manage screens for identities, lifecycle,
organization assignments, reporting assignments and documents. Each screen is
permission-gated with the standard Django view/add/change permissions of the
new models, so access is granted explicitly. No main-menu entry is added, which
keeps the existing Employee menu untouched for mobile/web compatibility.

## 6. Permissions

Standard Django permissions are created for `hris_employee` models. The policy
module exposes explicit helpers and never auto-grants. Company isolation is
enforced by `HorillaCompanyManager` on models with a company path and by
service-level checks before writes.

## 7. Verification per feature

Each feature gets service tests, API tests where applicable, permission and
company-isolation tests, historical-preservation tests, and compatibility
checks. Phase completion additionally runs the employee and organization
suites, `manage.py check`, and `makemigrations --check --dry-run`.

## 8. Known limitations (documented, not hidden)

- Movement workflow, approvals and future-dated application are Phase 3D, not
  here. The effective-dated records created here are the history substrate.
- `Employee.is_active` can still be written directly by legacy upstream code;
  lifecycle is the authoritative first-party path but a reconciliation job is
  deferred until movement work.
- UI screens are administrative list/form screens; there is no new employee
  self-service page beyond the additive API.
