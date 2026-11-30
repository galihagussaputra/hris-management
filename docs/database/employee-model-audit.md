# Employee Model Audit — HRIS Management

Discovery record, 2026-11-30. Source: vendored Horilla 2.4.0 backend (`backend/`) at commit `6c15617b8297b7a6775daa6c29aefcc48b1eb29f`. This is **analysis only** — no Phase 3 application code has been changed. Every finding below was verified against source with file/line evidence; no README assumption is used.

## 1. Current Employee model

| Item | Finding | Evidence |
|---|---|---|
| Class | `employee.models.Employee(models.Model)` — notably **not** a `HorillaModel` subclass | `backend/employee/models.py:68` |
| Primary key | Implicit Django `id` (`BigAutoField` via app default) | `backend/employee/models.py:68` |
| User link | `employee_user_id = OneToOneField(HorillaUser, null=True, blank=True)`; created on save when absent | `backend/employee/models.py:84-91,836-865` |
| Status field | `is_active = BooleanField(default=True)` — archive/unarchive semantics, not a lifecycle state machine | `backend/employee/models.py:135` |
| Onboarding flags | `is_from_onboarding`, `is_directly_converted` | `backend/employee/models.py:137-142` |
| History field | **No** `HorillaAuditLog` / `HistoricalRecords` / `history` field on `Employee` itself | `backend/employee/models.py:68-871` |

### Core fields (selected)

| Field | Definition | Purpose |
|---|---|---|
| `badge_id` | `CharField(max_length=50, null=True, blank=True)` | Business-facing badge/employee code; auto-generated on create by form/serializer when blank |
| `employee_user_id` | `OneToOneField(HorillaUser)` | Login/user account link |
| `employee_first_name`, `employee_last_name` | `CharField` | Identity |
| `email` | `EmailField(max_length=254, unique=True)` | Unique, but mutable contact identity |
| `phone`, `address`, `country`, `state`, `city`, `zip` | PII contact fields | Personal information |
| `dob`, `gender`, `marital_status`, `children` | PII | Personal information |
| `emergency_contact*`, `qualification`, `experience`, `additional_info` | PII / notes | Extended profile |
| `employee_profile` | Image field | Avatar (open media prefix in `base/media_access.py`) |

### Relationships

- `employee_user_id` → `horilla_auth.HorillaUser` (one-to-one).
- `EmployeeWorkInformation` — one-to-one via `employee_id`, holds company, job/department/manager, work contact dates and legacy salary fields (`backend/employee/models.py:912-1019`).
- `EmployeeBankDetails` — one-to-one via `employee_id` (`backend/employee/models.py:1107-1161`).
- `Document` (app `horilla_documents`) — FK to employee (`backend/horilla_documents/models.py:93-150`).
- Many downstream modules reference `employee_id` (attendance, leave, payroll, asset, PMS, offboarding, onboarding, helpdesk, project).

### Data integrity constraints

| Constraint | Evidence |
|---|---|
| `unique_together = ("employee_first_name", "employee_last_name", "email")` | `backend/employee/models.py:715` |
| `UniqueConstraint(fields=["badge_id"], condition=Q(badge_id__isnull=False), name="unique_badge_id")` — badge unique **only when non-null** | `backend/employee/models.py:724-728` |
| `email` unique at field level | `backend/employee/models.py:101` |
| Custom permissions `change_ownprofile`, `view_ownprofile` | `backend/employee/models.py:716-719` |
| Bank account-number uniqueness excludes the same employee | `backend/employee/models.py:1148-1161` |

## 2. Business logic and workflows

### Identity/badge

- Employee create/update form `EmployeeForm` auto-generates the next badge from `EmployeeGeneralSetting.badge_id_prefix` (default `PEP`) and enforces uniqueness plus "at least one digit" (`backend/employee/forms.py:243,277-344`; `backend/employee/models.py:1535-1542`; `backend/base/context_processors.py:414-424`).
- Badge is **editable** on update: `EmployeeForm` does not exclude `badge_id` (`backend/employee/forms.py:216-223`), and update views pass `instance=employee` (`backend/employee/views.py:1673-1687,1955+`).
- Self-edit paths deliberately exclude `badge_id`, `is_active`, name and email (`backend/horilla_api/api_serializers/employee/serializers.py:78-117`; test `backend/horilla_api/tests/test_employee_self_edit.py:65-79`).

### Active/archive handling

- `get_archive_status()` returns Archive / Un-Archive (`backend/employee/models.py:676-683`).
- `clean()`/`save()` prevent archiving when the employee is a reporting manager or is referenced by active recruitment/onboarding records (`backend/employee/models.py:441-540,826-834`).
- `sync_login_access()` mirrors `is_active` to `HorillaUser.is_active`; it is intentionally not called on every save (`backend/employee/models.py:418-439`). Test: `backend/employee/tests/test_archive_revokes_login.py`.
- Admin/list/filter expose active and archived records (`backend/employee/admin.py:48-65`; `backend/employee/forms.py:581`).

### Movement-like changes today

There is **no** movement entity. Job/department/manager changes are direct mutable updates to `EmployeeWorkInformation`, tracked only by simple-history/auditlog (`backend/employee/models.py:912-1050`). No draft/submitted/approval/effective/completed state exists, no future-dated application and no old/new value record as a workflow artifact.

### Existing lifecycle statuses elsewhere (not Employee)

- `Contract.contract_status` (draft/active/expired/terminated, etc.) — `backend/payroll/models/models.py:372-488`.
- `ResignationLetter.status`, `Offboarding.status`, task statuses — `backend/offboarding/models.py:40,153,377,751`.
- Leave request statuses — `backend/leave/models.py:1410`.
- Document status — `backend/horilla_documents/models.py:104`.

These are domain-specific statuses and must not be mistaken for a formal Employee lifecycle.

## 3. API endpoints and serializers

| Area | Finding | Evidence |
|---|---|---|
| Full serializer | `EmployeeSerializer(fields="__all__", read_only_fields=("employee_user_id",))`; badge auto-assigned on create but writable on full/HR update | `backend/horilla_api/api_serializers/employee/serializers.py:48-75` |
| Self serializer | `EmployeeSelfSerializer` allowlist; excludes badge, `is_active`, name, email | `backend/horilla_api/api_serializers/employee/serializers.py:78-117` |
| List/detail | Permission + subordinate + self checks | `backend/horilla_api/api_views/employee/views.py:111-143,288-341` |
| Create/delete | `employee.add_employee` / `employee.delete_employee` required | `backend/horilla_api/api_views/employee/views.py:162-168,235-244` |
| Update | HR (`employee.change_employee`), self, or reporting manager; self path uses `EmployeeSelfSerializer` and `ProfileEditFeature` global check | `backend/horilla_api/api_views/employee/views.py:170-234` |
| Bank details API | GET owner/manager/`employee.view_employeebankdetails`; POST/PUT `manager_or_owner_permission_required(..., "employee.add_employeebankdetails")`; DELETE uses change perm (hardened for GHSA-39gq-9wwx-p8hx) | `backend/horilla_api/api_views/employee/views.py:342-437`; `backend/horilla_api/tests/test_manager_target_scoping.py` |
| Work info API | GET owner/manager/perm; POST/PUT manager perm; DELETE perm required | `backend/horilla_api/api_views/employee/views.py:439-517` |
| Document API | Object-level authorization with tests | `backend/horilla_api/api_views/employee/views.py:939-1065`; `backend/horilla_api/tests/test_document_api_authz.py`, `test_api_write_target_scoping.py` |

Canonical prefix is `/api/v1/` with deprecated `/api/` alias (`docs/api/current-api-inventory.md`). Mobile mapping is in `docs/api/mobile-api-mapping.md`.

## 4. Permission behavior

- Web views use `@permission_required`, `@manager_can_enter`, `@owner_can_enter` decorators across `backend/employee/views.py` (create/update/archive/delete/bank/work info/document actions).
- Self-profile update uses `enter_if_accessible(feature="profile_edit", perm="employee.change_employee")` (`backend/employee/views.py:254-296`).
- Fine-grained tab rules in `backend/employee/cbv/accessibility.py`:
  - edit/password reset: manager/self/permission (`L13-43`);
  - block/unblock: permission + enabled setting (`L45-81`);
  - groups tab: self/manager/superadmin view, superadmin edit (`L93-129`);
  - documents tab: owner or `horilla_documents.view_document` (`L145-157`);
  - mail log/history/workshift have specific checks (`L160-204`); history tab requires `view_historicalemployeeworkinformation` or manager (`L193-203`).
- Company-scoped permission backend `base.auth_backends.CompanyScopedBackend` is active (`COMPANY_SCOPED_PERMISSIONS=True`), so group grants resolve per selected company; superusers bypass it.
- Media access: `backend/base/media_access.py` enforces per-file authorization for protected media, with open prefixes for avatars/policy attachments and owner/manager/participant/permission rules for model media.
- Observability scrubbing: `backend/horilla/observability.py:175-228` scrubs keys such as `account_number`, `bank_name`, `basic_pay`, `salary`, `password/token/secret`, `dob`, `emergency_contact`, `ssn/tax_id`, `phone`, `address`. This is defense in depth, **not** an access control.

### Sensitive-field classification (observed)

| Class | Fields | Current control surface |
|---|---|---|
| Identity/PII | name, email, phone, address, dob, gender, emergency contact | view perms, owner/manager checks, serializer allowlist |
| Compensation | `EmployeeWorkInformation.basic_salary`, `salary_hour` | personal tab gates on `employee.view_employee` or self (`backend/employee/templates/tabs/personal_tab.html:236-247`); note salary also lives on Contract |
| Banking | `EmployeeBankDetails.account_number`, `bank_name`, branch, codes | object-level API checks, tab access, media access |
| Documents | uploaded files, issue/expiry, status | document perms, owner checks, media access |
| User credentials | linked `HorillaUser`, password reset flows | accessibility rules, axes lockout, 2FA middleware |

Controls are functionally present but **distributed** across decorators, CBV accessibility helpers, serializer allowlists, template gates and media rules. There is no single field-level sensitivity policy in the model layer.

## 5. History and audit tracking

- `EmployeeWorkInformation` has `history = HorillaAuditLog(...)` (simple-history) — `backend/employee/models.py:1014-1019`; historical model in `backend/employee/migrations/0001_initial.py:863-1069`.
- `EmployeeBankDetails` has **no** simple-history field, but is in auditlog defaults.
- `Employee` has **no** simple-history field, but is in auditlog defaults (`backend/horilla_audit/registry.py:39-65`, `backend/horilla_audit/apps.py:9-21`, test `backend/horilla_audit/tests/test_default_tracked_models.py:24-76`).
- `BonusPoint` has `HorillaAuditLog` (`backend/employee/models.py:1317-1334`).
- `employee/history.py` aggregates cross-model history into the profile History tab using simple-history diffs or auditlog fallback (`backend/employee/history.py:1-391`; tab `backend/employee/cbv/employee_profile.py:291-402`).
- `HorillaAuditLog` is a `HistoricalRecords` wrapper (`backend/horilla_audit/models.py:97+`). Both `simple_history` and `auditlog` apps/middleware are enabled (`backend/horilla/settings/base.py:59,62,205,223`).

**Assessment:** Audit coverage exists but is uneven. Employee identity changes rely on auditlog; work-info changes have first-class simple-history; bank-details rely on auditlog only. A canonical strategy is needed before introducing immutable identifiers or lifecycle transitions.

## 6. Organization structure and movement (confirmation)

Present in `backend/base/models.py`:

| Model | Evidence |
|---|---|
| `Company(HorillaModel)` | `base/models.py:92-155` |
| `Department(HorillaModel)` — department name + M2M company | `base/models.py:213-302` |
| `JobPosition(HorillaModel)` — FK Department, M2M company, headcount | `base/models.py:304-407` |
| `JobRole(HorillaModel)` — FK JobPosition, M2M company, unique per position | `base/models.py:409-433` |
| `EmployeeType(HorillaModel)` — type + M2M company | `base/models.py:787-847` |
| `WorkType`, shift models | `base/models.py:435+` |

Absent (confirmed by model-class and migration searches):

- `Section`
- `HR Group` / `HrGroup`
- `Job Level`
- `Grade` (the string `"grade"` appears only as a leave condition type in `backend/leave/models.py:139,236`, not as an entity)
- `EmployeeMovement` / `Transfer` / `Promotion` / `Mutation` / `Reassignment`

This matches the Phase 0 record in `docs/database/current-data-model.md:24-28` and `docs/business-process/README.md:8-9`.

## 7. Identified gaps against HRIS Management requirements

| # | Requirement | Current state | Gap |
|---|---|---|---|
| G-01 | Immutable unique employee identifier | `badge_id` is nullable, conditionally unique, editable; `email` unique but mutable; pk/user are not business identifiers | Add dedicated immutable, non-null, unique identifier with generation, backfill and immutability enforcement; decide relationship to `badge_id` |
| G-02 | Employee lifecycle statuses | Only `is_active` boolean | Add formal state machine (draft/active/on-leave/terminated as specified), effective dating, transition rules, login/permission integration |
| G-03 | Sensitive-field controls | Distributed decorators/serializers/templates/media rules | Define a single field-level classification and policy matrix (view/edit/export/API/media/audit); review salary duplication between WorkInfo and Contract |
| G-04 | Employee change history | Uneven simple-history/auditlog coverage | Choose canonical history strategy for identity, work info and bank details; guarantee complete immutable audit trail |
| G-05 | Organization structure | Department/JobPosition/JobRole/EmployeeType exist | Add Section, HR Group, Job Level, Grade and effective-dated assignments; separate reporting manager from org unit; org chart impact |
| G-06 | Employee movement workflow | No movement model; direct WorkInfo edits | Add draft → submitted → manager → HR → final approval → scheduled → effective → completed workflow with future-dated application, old/new values, documents, rejection/cancel/resubmit and audit trail |

## 8. Recommended implementation approach

All Phase 3 changes must remain in dedicated first-party `backend/hris_*` apps; upstream models, views, serializers and migrations stay untouched.

1. **`hris_employee`** — immutable identifier + lifecycle:
   - One-to-one `EmployeeIdentity` linked to `base.employee.Employee` with `employee_code` (unique, non-null, generated server-side), immutable after creation (model `save()`/validator guard + DB trigger or check constraint where portable), and a backfill migration for existing employees.
   - `EmployeeLifecycle` records with `status`, `effective_from`, `effective_to`, `reason`, `created_by`, and transition validation. Keep `is_active` as the compatibility projection; explicitly define which transitions flip it and call `sync_login_access()`.
   - Sensitive-field policy module (`hris_employee/policies.py`) classifying fields and centralizing "can view/edit" decisions for services and API serializers; do not replace upstream decorators, add a first-party policy service used by new code.
2. **`hris_organization`** — missing org entities:
   - `Section`, `HRGroup`, `JobLevel`, `Grade` with company M2M via `HorillaCompanyManager`, plus `EffectiveOrgAssignment` for employee→org-unit history. Hierarchy validation must reject cycles and cross-company links. Reporting manager remains on `EmployeeWorkInformation` and is not conflated with org-unit heads.
3. **`hris_movement`** — workflow:
   - `EmployeeMovement` with state machine, old/new value snapshots, effective date, documents, actor timestamps, and a scheduler task that applies effective-dated changes to `EmployeeWorkInformation` through a single service used by both web and mobile APIs.
   - Zustand-equivalent on backend is not applicable; reuse upstream services where they exist and wrap them in first-party services with transaction boundaries.
4. **API** — versioned `/api/v1/` first-party endpoints with DRF serializers, company scoping, permission classes, and contract tests against the mobile client (Phase 4 gate).
5. **Tests** — model constraints, transition rules, effective-dated application, permission matrix, concurrent approval, and history completeness before any Phase 3 item is called PASS.

## 9. Potential migration risks

| Risk | Detail | Mitigation |
|---|---|---|
| Existing `badge_id` nulls | `badge_id` is optional; a non-null unique `employee_code` needs a deterministic backfill (prefix + padded pk or uuid suffix) | Generate in a data migration inside `hris_employee`; validate no collisions; run on a copy first |
| `badge_id` collisions with new codes | Existing badge values may look like generated codes | Keep namespaces distinct (e.g. `EMP-` prefix) or add a separate column; document mapping |
| Lifecycle vs `is_active` drift | Upstream code writes `is_active` directly in many places | Treat `is_active` as a projection; add a reconciliation service and tests; avoid dual writes in new code |
| Audit model bloat | Adding simple-history to Employee creates a large historical table | Decide auditlog vs simple-history deliberately; if both, document query paths and retention |
| Company scoping | New models with `company_id` must use `HorillaCompanyManager` or appear in `base.checks.EXEMPT` with a reviewed reason | Use the manager; `manage.py check` must stay clean |
| Cross-app FK cycles | `hris_movement` referencing employee/work-info and org models may create circular imports | Use string references and first-party service layers; do not patch upstream `related_name`s |
| Worker/scheduler concurrency | Future-dated movement application must be idempotent under multiple replicas | Use DB transactions, row locks and a single-run scheduler replica (already one in Compose) |
| Mobile compatibility | New fields must not break existing upstream serializers used by the shipped Flutter app | Add new endpoints/fields additively; keep deprecated `/api/` alias behavior unchanged |

## 10. Decision status

This audit is **discovery only**. No Phase 3 implementation has been started and no application code was modified for the gaps above. Phase 3 readiness verdict: **READY FOR APPROVAL** — the gap list, recommended app boundaries and migration risks are documented, but implementation requires explicit approval per the current scope.
