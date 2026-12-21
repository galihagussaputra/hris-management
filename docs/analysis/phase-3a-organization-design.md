# Phase 3A — Organization Structure Design (Review Draft)

Status: **DESIGN ONLY — NOT IMPLEMENTED**. Prepared/updated 2026-11-30 for explicit review. No Phase 3A models, migrations, serializers, views, URLs, settings entries, or frontend code have been created. Implementation requires explicit approval after this document is reviewed.

Scope: Phase 3A of the HRIS Management roadmap. It covers the functional organization hierarchy and separate job-architecture taxonomies. Employee assignments (3B) and movement workflow (3C) are out of scope, but their reference-retention requirements are recorded here.

## Sources and confidence

- `docs/database/employee-model-audit.md`, `docs/database/current-data-model.md`, `docs/implementation/implementation-roadmap.md`, `docs/development/git-workflow.md`.
- User-approved requirement: `Company → Department → Section → Group → Job Title`, with `Job Level`, `Grade`, and `Position` kept as separate concepts.
- Two completed read-only discovery passes (2026-11-30): (1) upstream model/field/migration evidence; (2) API routes, DRF configuration, permission codenames, company-scoped grants, and date-pattern precedents. All source-level statements below cite exact paths and lines. Confidence in confirmed facts is **High** because they were read directly from the vendored source. Proposed entities, constraints, and routes are **design proposals**, not existing behavior.

Confirmed dependencies (source-verified):

- Upstream models and migrations remain authoritative: `base.Company`, `base.Department`, `base.JobPosition`, `base.JobRole`, `base.EmployeeType`, `base.WorkType`; `employee.EmployeeWorkInformation`.
- Auth and tenancy: `CompanyScopedBackend`, `CompanyGroupAssignment`, `HorillaCompanyManager`, `base/checks.py`, `horilla/horilla_middlewares.py`.
- API baseline: DRF auth/permission configuration in `backend/horilla/settings/base.py:110-123`; org endpoint views in `backend/horilla_api/api_views/base/views.py:148-333`.
- First-party app precedent: `backend/hris_branding/apps.py:15-42`, `local_settings.py:14-26`.

Assumptions (not yet approved):

- The first-party app name `hris_organization` and model names below are proposals.
- Proposed through tables for M2M company scope are a recommendation pending review of the uniqueness strategy (§9).
- Exact new API paths are intentionally **not asserted** here; they must be chosen at implementation time and registered through the AppConfig pattern used by `hris_branding`.
- Phase 3B/3C assignment and movement models are not designed; this document only guarantees they will have stable, protected references.

---

## 1. Confirmed facts

| # | Confirmed fact | Exact source evidence | Confidence |
|---|---|---|---|
| C-1 | `base.Company` is the only concrete Company model; it is intentionally unscoped (`models.Manager()`) and exempt from tenancy checks. | `base/models.py:92-121`, `:109`; `base/checks.py:19-22` | High |
| C-2 | `base.Department.company_id` is **ManyToMany**, blank allowed; manager is `HorillaCompanyManager()`; no self-parent field; duplicate check reads `_thread_locals.request.POST`. | `base/models.py:213-249`, `:221`, `:223`, `:233-249`, `:295-298` | High |
| C-3 | `base.JobPosition` has non-null `department_id` FK `PROTECT`, M2M `company_id`, `headcount`, and vacancy helpers. It is a staffing/vacancy entity. | `base/models.py:304-380`, `:312-318`, `:319-327`, `:329`, `:339-380` | High |
| C-4 | `base.JobRole` has `unique_together = ("job_position_id","job_role")`; it is not JobLevel, Grade, or JobTitle. | `base/models.py:409-429` | High |
| C-5 | No upstream `Section`, organizational `Group`, `JobTitle`, `JobLevel`, `Grade`, effective-date, parent-FK, or cycle-detection domain implementation exists. | `horilla_views/generic/cbv/views.py:1479`; `base/sidebar.py:348`; `base/models.py:158-210` (`CompanyGroupAssignment` = user × company × auth.Group); `master_import/datasets/employees.py:245-250`; `base/methods.py:491-530`, `558-595`, `598-637`, `1354-1381` | High |
| C-6 | Upstream org models inherit `horilla_history = AuditlogHistoryField()` but are not in the default simple-history registry; first-party history must be declared explicitly. | `horilla/models.py:137`; `horilla_audit/registry.py:39-65`; `horilla_audit/models.py:97-106`; `employee/models.py:1014-1019` | High |
| C-7 | `HorillaCompanyManager` scopes from thread-local selected company; no company context returns an unfiltered queryset; specific-company filter intentionally includes null-company rows. | `base/horilla_company_manager.py:143-355`, `:222-265`, `:227-228`, `:233-254`, `:256-259`; `horilla/horilla_middlewares.py:157-162`; `base/horilla_company_manager.py:68-140` | High |
| C-8 | `base/checks.py:60-104` emits `horilla.tenancy.W001`; first-party precedent extends `EXEMPT` in `hris_branding/apps.py:37-42`. | `base/checks.py:60-104`; `hris_branding/apps.py:33-42` | High |
| C-9 | DRF default permission is **only** `IsAuthenticated`. `DjangoModelPermissions` is not configured anywhere in the repository; GET/view mapping is not performed by DRF for these endpoints. | `backend/horilla/settings/base.py:110-123`; `backend/horilla_api/api_views/base/views.py:150,197,244,291` | High |
| C-10 | Org API views use explicit `permission_required` decorators: GET `view_*`, PUT `change_*`, POST `add_*`, DELETE `delete_*`; API denial is HTTP 401 with `{"message":"No permission"}`. | `horilla_api/api_views/base/views.py:148-333`; `horilla_api/api_decorators/base/decorators.py:246-261` | High |
| C-11 | Effective org API paths are `/api/v1/base/companies/`, `departments/`, `job-positions/`, `job-roles/`, `worktypes/`; legacy `/api/` aliases exist; trailing slashes are used for these base routes. | `horilla_api/apps.py:9-47`, `:34-39`; `horilla_api/urls.py:38-54`, `:41`; `horilla_api/api_urls/base/urls.py:5-39` | High |
| C-12 | `COMPANY_SCOPED_PERMISSIONS` defaults True; `CompanyScopedBackend` replaces `ModelBackend` (not alongside it) and resolves group grants from `CompanyGroupAssignment` for the selected company, with documented union fallbacks. Direct `user_permissions` remain global; superusers bypass backends. | `backend/horilla/settings/base.py:500-504`, `:628-638`; `backend/base/auth_backends.py:1-22`, `:31-44`, `:46-64`, `:212-244` | High |
| C-13 | Company codenames are Django defaults: `base.view_company`, `add_company`, `change_company`, `delete_company` (and the equivalent for Department, JobPosition, JobRole, EmployeeType). Baseline grants are recorded in `perm_baseline.json`. | `base/models.py:92-121`, `:213-249`, `:304-337`, `:409-429`, `:787-841`; `backend/perm_baseline.json:106,109,117,125-126,142,153,156,164,172-173,189,200,203,211,219-220,236,247,250,258,266-267,283` | High |
| C-14 | API JWT authentication refuses users without a resolvable company; no-context data queries are unfiltered, so API/view/service checks are mandatory. | `horilla_api/authentication.py:47-118`, `:110-117`; `horilla_api/tests/test_tenant_scoping.py:153-180`; `base/horilla_company_manager.py:227-228` | High |
| C-15 | Upstream has no effective-date fields on org models; closest date-bounded precedent is payroll `Contract` with org snapshots and overlap validation. | `payroll/models/models.py:364-407`, `:495-528`, `:1084-1113`, `:1170-1233`, `:1236-1241`; `payroll/methods/contract_periods.py:47-78` | High |
| C-16 | `EmployeeWorkInformation` is a current-state one-to-one row with org FKs; it is not a dated assignment history table. | `employee/models.py:912-1027`, `:925-988`, `:1000-1027` | High |
| C-17 | No direct tests exist for the upstream org API views; JWT auth is tested on `/api/employee/employee-type/`. | `horilla_api/tests/test_jwt_auth.py:47-72`; discovery grep for `CompanyView`/`DepartmentView`/`JobPositionView`/`JobRoleView`/`WorkTypeView` in tests returned none | High |
| C-18 | First-party apps append routes from `AppConfig.ready()`; `hris_branding` exposes a public API with `AllowAny` and a web permission `hris_branding.change_brandingprofile`. | `hris_branding/apps.py:22-31`; `hris_branding/urls.py:11-26`; `hris_branding/api_views.py:18-19`; `hris_branding/views.py:27-28,55-57` | High |

---

## 2. Design decisions

| # | Decision | Rationale | Alternative rejected |
|---|---|---|---|
| D-1 | Reuse upstream `Company`, `Department`, `JobPosition`, `JobRole`, `EmployeeType`; add first-party `Section`, `Group`, `JobTitle`, `JobLevel`, `Grade`, `PositionTitleMapping` in `hris_organization`. | Preserves provenance, migrations, and upstream upgrades. | Patching `base` models/migrations. |
| D-2 | Company–Department cardinality is **M:N** (`Department.company_id` M2M). A Section has one upstream Department parent, and its company scope must be a subset of that Department's company set. | Matches `base/models.py:221`; avoids inventing a single Company parent. | Treating Company→Department as single-parent 1:N. |
| D-3 | `Group.section_id` and `JobTitle.group_id` use `on_delete=PROTECT`, not `CASCADE`; deletes are replaced by soft archive (`is_active=False`) until 3B/3C FK strategy is approved. | Historical assignments and audit snapshots must not be silently destroyed; `PROTECT` makes accidental deletion explicit. | `CASCADE` on hierarchy FKs. |
| D-4 | All FKs to upstream rows (`Department`, `JobPosition`) use `PROTECT`; no upstream row is rewritten by 3A. | Same retention rule; upstream vacancy helpers keep working. | Writing mapped titles into `JobPosition` or `EmployeeWorkInformation`. |
| D-5 | `JobTitle.is_confidential` is **not** a taxonomy field. Access sensitivity is an access-policy concern and is deferred to a policy design in 3B. | Taxonomy nodes classify work; authorization must be enforced by permissions/policy, not a boolean on a classification record. | Storing a security decision on `JobTitle` in 3A. |
| D-6 | `PositionTitleMapping` validates both Department and Company compatibility (§8.7). | Prevents a title in one department/company being attached to a Position in another. | Name-only backfill without scope checks. |
| D-7 | Company scope is stored as a first-party M2M with an explicit through table per node so DB uniqueness can be enforced per `(node, company)`; child scope ⊆ parent scope is validated in a service layer. | Django cannot express “unique per company” across an implicit M2M; upstream `Holidays` shows conditional constraints work only with concrete FK scope (`base/models.py:2963-2981`). | Relying only on application checks. |
| D-8 | Effective-date overlap uses a stable `code` when present; otherwise `name` is the identity key and must not be mutated in place—changing a code-less node creates a new dated record. | Avoids silently rewriting history for records without a code. | Treating name as freely editable while retaining old validity rows. |
| D-9 | Concurrent writes serialize on the parent row with `select_for_update()` inside `transaction.atomic()`; DB constraints remain the final guard. | Upstream has no row-level scheduler processing for taxonomy; this is sufficient for 3A. | Unlocked read-validate-save. |
| D-10 | New API routes will be registered from `hris_organization/apps.py` via `urlpatterns.append(...)`, following `hris_branding`; no legacy `/api/` alias. Exact paths are deliberately left open in this review. | Avoids inventing endpoints and preserves compatibility rules. | Adding routes directly to `horilla/urls.py` or extending `/api/`. |
| D-11 | API authorization follows the existing pattern: `permission_classes=[IsAuthenticated]` plus explicit `permission_required` decorators with the real codenames; no `DjangoModelPermissions` is introduced. | Matches confirmed source behavior (C-9/C-10). | Assuming DRF maps GET to view permission automatically. |
| D-12 | Archive, not delete, is the lifecycle operation; `PROTECT` guarantees Phase 3B/3C can still reference nodes. Upstream contract snapshots are the precedent (`payroll/models/models.py:495-528`, `:1170-1187`). | Protects historical references even if business units are reorganized. | Hard-deleting or reusing upstream `is_active` as a lifecycle state machine. |

---

## 3. Unresolved questions

| # | Question | Required decision before implementation |
|---|---|---|
| Q-1 | Should `base.JobPosition` remain the sole “Position” entity with `JobTitle` strictly separate? | Reviewers confirm D-1; no upstream field rename. |
| Q-2 | Should per-company uniqueness use explicit through tables (D-7), or is parent-scoped uniqueness plus service validation acceptable? | Approve or revise D-7; affects `0001_initial`. |
| Q-3 | Should `code` become mandatory for every node so effective dating has a stable key (D-8)? | If optional, accept name-as-identity and immutable-name rule. |
| Q-4 | Should effective dating exist on taxonomy nodes at all, or only on 3B employee assignments? | Confirm node dates are metadata, not the authoritative temporal record. |
| Q-5 | How should `PositionTitleMapping` treat upstream Positions with empty `company_id` but a Department with companies? | Decide Department fallback rule in §8.7; currently proposed as overlap with Department scope. |
| Q-6 | Is `is_confidential` required at all, and if so which policy layer consumes it? | Access-policy design in 3B; not in 3A taxonomy. |
| Q-7 | Do new first-party permissions need to be seeded into default groups/fixtures (`base/signals.py:262-336`, `494-520`)? | Review grant policy; no new grants are created by this design. |
| Q-8 | What exact new API paths will be used? | Chosen during implementation; not asserted here. |
| Q-9 | Can mobile contract tests be run before 3A API work? | Phase 4 gate; Flutter SDK is unavailable locally. |

---

## 4. Implementation risks

| # | Risk | Mitigation |
|---|---|---|
| R-1 | M2M company scope makes DB uniqueness and subset validation hard. | Explicit through tables + service validation + tests; unresolved Q-2. |
| R-2 | `HorillaCompanyManager` shows null-company rows when a company is selected (`base/horilla_company_manager.py:256-259`). | Enforce non-empty, subset-valid company sets in `clean()` and service; never rely on manager alone. |
| R-3 | No-context API/shell queries are unfiltered (`base/horilla_company_manager.py:227-228`). | Explicit view/service object checks; JWT tenant refusal (`horilla_api/authentication.py:110-117`). |
| R-4 | `CASCADE` would erase audit/assignment history. | `PROTECT` + archive (D-3/D-12). |
| R-5 | Request-dependent upstream duplicate checks (`base/models.py:233-249`, `:456-470`, `:825-841`) would be bypassed by API writes. | Request-independent service validation for web and API. |
| R-6 | Upstream has no cycle detection (`base/methods.py:491-530` etc.). | First-party visited-set guard in service and `clean()`. |
| R-7 | Permission grants may be silently widened if new codenames are auto-added to default groups. | No fixture/signal seeding in 3A; explicit grant review in Q-7. |
| R-8 | Name-only mapping could attach a title to the wrong department/company. | Department + Company validation in `PositionTitleMapping` (D-6). |
| R-9 | Mobile/health contract drift (`product:"horilla"`, `API_VERSION=1`). | 3A does not touch these; rebranding audit keeps them unchanged. |
| R-10 | Audit table growth from `HorillaAuditLog`. | Accept upstream default; document retention later. |

---

## 5. Required regression tests

Test IDs will be recorded in `docs/testing/test-results.md` as `O-01`… when implemented. No test below has been executed for 3A.

| Area | Required test | Evidence rule |
|---|---|---|
| Model integrity | Required fields, `PROTECT` on all upstream/FK links, parent/child uniqueness, non-empty company scope, scope subset | Must run and log `OK` |
| Hierarchy | Self-parent, two-node cycle, deeper cycle rejected; archive instead of delete | Must run and log `OK` |
| Effective dating | Ordering, overlap for same code/name per parent, immutable code-less name rule | Must run and log `OK` |
| Concurrency | Two overlapping writes serialized by `select_for_update()`; DB constraint rejects races | Must run and log `OK` |
| Mapping | `PositionTitleMapping` rejects Department mismatch and Company mismatch; upstream rows unchanged | Must run and log `OK` |
| Tenancy | `HorillaCompanyManager` scoping, no-context denial, cross-company direct-PK denial | Must run and log `OK` |
| Permissions | Each endpoint returns 401 without auth and 403/401 per actual decorator codename; superuser bypass unchanged | Must run and log `OK` |
| API regression | Existing `/api/v1/base/*` org endpoints return unchanged payloads; no `/api/` alias for new routes | Must run and log `OK` |
| Migration | `0001_initial` applies on fresh PostgreSQL; `showmigrations`; `makemigrations --check --dry-run`; reversible on scratch DB | Must run and log `OK` |
| System checks | `python manage.py check`, `python manage.py check --fail-level WARNING --tag horilla.tenancy` | Must run and log `OK` |
| Broad regression | `python manage.py test hris_branding` (19 tests), `python manage.py test horilla_api` (150 tests), Compose `config -q` dev/prod | Must run and log `OK`; no result marked PASS without output |
| Mobile | `flutter analyze`, `flutter test`, live contract | NOT TESTED until Flutter SDK/Phase 4 gate |

---

## 6. Upstream organization models and dependencies

| Upstream model | Disposition | Source evidence | Design note |
|---|---|---|---|
| `base.Company` | Reuse | `base/models.py:92-121`; fields 97-111; `unique_together=["company","address"]` 120; plain `models.Manager()` 109; `EXEMPT` at `base/checks.py:21` | Only concrete Company model. No parent/effective dates. Must not be duplicated. |
| `base.Department` | Reuse | `base/models.py:213-301`; `company_id` M2M 221; manager 223; `clean()` 233-249; `save()` 295-298 | No self-FK. Its duplicate check is request-dependent; first-party validation must not copy it. |
| `base.JobPosition` | Reuse as `Position` | `base/models.py:304-380`; `department_id` FK `PROTECT` 312-317; M2M 318; `headcount` 319-327; manager 329; helpers 339-380 | Staffing/vacancy entity, **not** JobTitle. Keep `EmployeeWorkInformation` untouched. |
| `base.JobRole` | Reuse, downstream compatibility | `base/models.py:409-432`; unique 429; manager path 420 | Not a hierarchy level, JobLevel, or Grade. |
| `base.EmployeeType` | Reuse (3B/C) | `base/models.py:787-846`; M2M 793; manager 795; request-POST `clean()` 825-841 | Employment taxonomy, not an org node. |
| `base.WorkType`, shifts/rotas | Out of scope | `base/models.py:435-784`, `849-1495` | Reuse unchanged; no general effective-dating framework. |

Dependencies:

- `EmployeeWorkInformation` (`employee/models.py:912-1027`) references `department_id` 925-931, `job_position_id` 932-938, `job_role_id` 939-945, `reporting_manager_id` 946-953, `company_id` 982-988; `save()` calls `full_clean()` 1025-1027. Reporting manager is a reporting line, not an org unit.
- Recruitment reads `JobPosition.filled_count()` / `open_vacancy_count()` / `available_vacancies()` (`base/models.py:339-380`); the bridge is additive/read-only.
- Upstream migrations are never edited. Relevant history: `base/migrations/0001_initial.py`, `0002_initial.py`, `0022_jobposition_headcount.py:13-17`.

---

## 7. Proposed hierarchy and separate concepts

```text
Company (upstream base.Company; M2M scope on Department)
└── Department (upstream base.Department; company M2M)
    └── Section (new hris_organization.Section)
        └── Group (new hris_organization.Group; NOT auth.Group)
            └── Job Title (new hris_organization.JobTitle)
```

| Relationship | Cardinality | Notes |
|---|---|---|
| Company ↔ Department | **M:N** (upstream M2M) | A Department may be scoped to several Companies. Descendant scope must be a subset of the parent Department's company set. |
| Department → Section | 1:N | Section FK to upstream Department, non-null, `PROTECT`. |
| Section → Group | 1:N | Non-null, `PROTECT`. |
| Group → JobTitle | 1:N | Non-null, `PROTECT`. |
| JobTitle → Position | 1:N via additive bridge | Upstream `JobPosition` unchanged; `PositionTitleMapping` is read-only with respect to upstream rows. |
| Company → JobLevel / Grade | 1:N taxonomy | Independent of the functional hierarchy. |
| Employee → nodes | deferred to 3B | Effective-dated assignment records will reference these nodes later. |

Four distinct concepts:

| Concept | Representation | Meaning | Upstream relationship |
|---|---|---|---|
| Job Title | New `hris_organization.JobTitle` | Functional classification under a Group; no headcount, vacancy, or salary. | Additive bridge to `base.JobPosition`. |
| Job Level | New `hris_organization.JobLevel` | Seniority band; independent taxonomy. | Not derivable from `JobRole`. |
| Grade | New `hris_organization.Grade` | Career/compensation band; no salary values in 3A. | No upstream `Grade` model. |
| Position | Upstream `base.JobPosition` | Funded seat/vacancy with headcount helpers. | Reuse unchanged. |

Decision rule: “what does the employee do?” → JobTitle; “how senior?” → JobLevel; “which band?” → Grade; “which funded seat?” → Position; “which permission group?” → auth `Group` (unrelated).

---

## 8. Proposed entities and fields

All new models live in `backend/hris_organization/models.py` and inherit a shared abstract base providing audit fields, company scoping, and validation hooks.

### 8.1 `OrganizationBase` (abstract)

| Field | Type | Nullability / default | Purpose |
|---|---|---|---|
| `name` | CharField(max_length=150) | required | Display name. |
| `code` | CharField(max_length=50) | optional, blank | Stable business key; unique when supplied. |
| `description` | TextField | blank | Notes. |
| `effective_from` | DateField | optional | Start of validity; null = from the beginning. |
| `effective_to` | DateField | optional | End of validity; null = open-ended. |
| `company_id` | M2M `base.Company` through first-party table | required (non-empty via `clean()`) | Company scope compatible with `HorillaCompanyManager`. |
| `is_active` | inherited from `HorillaModel` | default True | Soft archive only. |
| `history` | `HorillaAuditLog` | n/a | Explicit snapshot history. |

### 8.2 Concrete nodes

| Model | Parent field | Parent `on_delete` | Uniqueness | Notes |
|---|---|---|---|---|
| `Section` | `department_id` → `base.Department` | `PROTECT` | `(department_id, name)`; `(department_id, code)` when code non-empty | Scope ⊆ Department company set. |
| `Group` | `section_id` → `Section` | `PROTECT` (was draft `CASCADE`) | `(section_id, name)`; `(section_id, code)` | Not `auth.Group`. Protected for 3B/3C history. |
| `JobTitle` | `group_id` → `Group` | `PROTECT` (was draft `CASCADE`) | `(group_id, name)`; `(group_id, code)` | `is_confidential` removed; see D-5. |
| `JobLevel` | none | n/a | per-company name/code | Independent taxonomy. |
| `Grade` | none | n/a | per-company name/code | No salary fields. |

### 8.3 `PositionTitleMapping` compatibility bridge

| Field | Type | Notes |
|---|---|---|
| `job_position` | `OneToOneField(base.JobPosition, PROTECT)` | Upstream Position remains untouched; one Position maps to at most one JobTitle. |
| `job_title` | `FK(JobTitle, PROTECT)` | One JobTitle may map to many Positions. |
| `mapped_at`, `mapped_by` | audit fields | Provenance; no upstream write. |

Validation (D-6):

1. **Department compatibility:** `job_position.department_id` must equal the JobTitle's ancestor Department (`job_title.group.section.department_id`). Cross-department mapping is rejected.
2. **Company compatibility:** the intersection of `job_position.company_id` and the JobTitle's `company_id` must be non-empty, and the JobTitle scope must not contain a company absent from the Position's effective company set. If the Position's M2M is empty (upstream allows blank at `base/models.py:318`), the Department's M2M (`base/models.py:221`) is the fallback effective scope; if both are empty, reject. Treat the fallback as an assumption pending Q-5.
3. Only exact matches are allowed in any future backfill; name-only similarity is insufficient. Backfill is a separate logical commit and never updates upstream rows.

### 8.4 Reference retention for Phase 3B/3C

- All hierarchy FKs and upstream FKs use `PROTECT`; archive via `is_active=False` is the lifecycle operation.
- Upstream contract precedent: contracts snapshot org fields (`payroll/models/models.py:495-528`) and copy current work info at `:1170-1187` rather than relying on mutable nodes.
- Future 3B assignments and 3C movements will FK to these nodes with `PROTECT`; 3A must not create a deletion path that removes a referenced node.
- Audit snapshots remain available via `HorillaAuditLog` after archiving.

---

## 9. Integrity strategy

| Concern | Strategy | Source/decision |
|---|---|---|
| Company M2M | First-party through table per node with `UniqueConstraint(node, company)`; M2M still exposed as `company_id` for `HorillaCompanyManager`. | D-7; M2M precedent `base/models.py:221,318,418`; conditional constraint precedent `base/models.py:2963-2981`. |
| Scope subset | In `clean()` and API service: child company set ⊆ parent company set; non-empty set required; reject upstream null-company leakage from manager. | `base/horilla_company_manager.py:227-228,256-259`. |
| Unique name/code | DB `UniqueConstraint(parent, name)` and `UniqueConstraint(parent, code, condition=~Q(code=""))`; application validation for company-level taxonomies. | D-7; upstream `JobRole.unique_together` at `base/models.py:429`. |
| Effective-date overlap | Reject `effective_to < effective_from`; reject overlapping validity for the same `(parent, business key)`, where business key = code if present else name. Comparisons are inclusive: existing `from <= new to` and `(existing to is null or new from <= existing to)`. | D-8; date-range precedent `payroll/methods/contract_periods.py:47-78`, `base/models.py:2963-2981`. |
| Records without code | `name` is the identity key and is immutable for a dated record; changing it creates a new record with new dates rather than rewriting history. Mandatory-code option remains Q-3. | D-8. |
| Concurrent writes | `transaction.atomic()` + `select_for_update()` on the parent row (and upstream Department for Section) before validation; DB constraints as final guard; no scheduler processing in 3A. | D-9; no upstream taxonomy scheduler exists. |
| Cycle detection | Visited-set guard in service and `clean()`; upstream reporting loops are unbounded (`base/methods.py:491-530` etc.). | C-5. |
| Request-independent validation | Service layer used by both web and API; do not copy `_thread_locals.request.POST` pattern. | `base/models.py:233-249,456-470,825-841`. |
| Change history | `HorillaAuditLog` explicitly declared on every first-party model. | C-6. |

No employee PII is introduced in 3A; only unit names, codes, descriptions, and dates are stored.

---

## 10. Migration and compatibility

1. Add first-party app `hris_organization`; register after upstream apps in `local_settings.py:14-18`; extend `base.checks.EXEMPT` only if justified (precedent `hris_branding/apps.py:37-42`).
2. `0001_initial.py` creates the through tables and concrete models. No upstream migration is edited.
3. No data migration in the initial commit. Existing employees keep `department_id`, `job_position_id`, `job_role_id`, and `reporting_manager_id` (`employee/models.py:925-953`) unchanged.
4. Any later `PositionTitleMapping` backfill is a separate logical commit with dry-run report, exact matching, and the §8.3 scope checks; it never updates upstream rows.
5. Rollback uses reversible Django migrations on scratch databases; no destructive SQL, volume reset, or history rewrite.
6. `makemigrations --check --dry-run` and both `manage.py check` variants must pass after each commit.

---

## 11. Company scoping and permissions (verified)

- `COMPANY_SCOPED_PERMISSIONS=True` (`backend/horilla/settings/base.py:500-504`); `AUTHENTICATION_BACKENDS` uses `CompanyScopedBackend` **instead of** `ModelBackend` (`:628-638`).
- Group grants are resolved per selected company through `CompanyGroupAssignment` (`base/auth_backends.py:31-44`; model `base/models.py:158-210`, unique at `:195`); no context falls back to work-info company then union (`:46-64`). Direct `user_permissions` remain global (`:212-244`); superusers bypass backends.
- `Company` itself is intentionally unscoped (`base/models.py:109`; `base/checks.py:19-22`).
- Web views: `@permission_required` with real codenames (`horilla/decorators.py:42-52`; `horilla_views/cbv_methods.py:291-306`); delete via `delete_permission()` (`horilla/decorators.py:84-108`).
- API: default `IsAuthenticated` only (`backend/horilla/settings/base.py:110-123`); org views add `permission_required` decorators (`horilla_api/api_decorators/base/decorators.py:246-261`) and `permission_classes=[IsAuthenticated]` (`api_views/base/views.py:150,197,244,291`). **No `DjangoModelPermissions`** is used; GET is gated by an explicit `view_*` decorator, not DRF method mapping.
- Codenames are Django defaults, e.g. `base.view_department`, `base.add_department`, `base.change_department`, `base.delete_department`; baseline grants in `backend/perm_baseline.json` (lines listed in C-13). New first-party codenames will be auto-created but not granted by 3A (Q-7).
- Data layer: `HorillaCompanyManager` (`base/horilla_company_manager.py:143-355`); `DistinctGuardMixin` (`:68-140`); token tenant refusal (`horilla_api/authentication.py:47-118`).
- Reporting manager remains `EmployeeWorkInformation.reporting_manager_id` (`:946-953`) and is not used for org permission inheritance.

---

## 12. API surface

Reused upstream endpoints (unchanged; exact and verified):

| Resource | Paths | View | Permission behavior |
|---|---|---|---|
| Job positions | `/api/v1/base/job-positions/`, `/api/base/job-positions/` | `api_views/base/views.py:148-192` | GET `view_jobposition` 152; PUT `change_jobposition` 167; POST `add_jobposition` 178; DELETE `delete_jobposition` 186; `IsAuthenticated` 150 |
| Departments | `/api/v1/base/departments/`, `/api/base/departments/` | `:195-239` | GET `view_department` 199; PUT 214; POST 225; DELETE 233; `IsAuthenticated` 197 |
| Job roles | `/api/v1/base/job-roles/`, `/api/base/job-roles/` | `:242-286` | GET `view_jobrole` 246; PUT 261; POST 272; DELETE 280; `IsAuthenticated` 244 |
| Companies | `/api/v1/base/companies/`, `/api/base/companies/` | `:289-333` | GET `view_company` 293; PUT 308; POST 319; DELETE 327; `IsAuthenticated` 291 |
| Work types | `/api/v1/base/worktypes/`, `/api/base/worktypes/` | `:336-377` | GET has no decorator 340-350; POST 352 (200); PUT 360; DELETE 371 |
| Employee types | `/api/v1/employee/employee-type/`, `/api/employee/employee-type/` | `api_views/employee/views.py:82-99` | `IsAuthenticated` 90; no `permission_required`; no missing-object handling 93-96 |

Route evidence: `horilla_api/apps.py:34-39`, `horilla_api/urls.py:38-54`, `horilla_api/api_urls/base/urls.py:5-39`, `horilla_api/api_urls/employee/urls.py:12-17`. Pagination is 20 by default (`base.py:124`) and `?page_size=` caps at 100 (`api_methods/base/pagination.py:6-27`). API denial for `permission_required` is 401 (`api_decorators/base/decorators.py:246-261`); manager-style denials are 403 (`:44-63`), which is a different decorator and not used by org CRUD.

New first-party routes: **not specified in this draft**. They will be added from `hris_organization/apps.py` using the `hris_branding` AppConfig pattern (`hris_branding/apps.py:22-31`), inherit DRF auth/throttles/pagination, use the same service layer and codenames, and will **not** be added to the deprecated `/api/` alias. Exact paths require review before implementation (Q-8).

---

## 13. Mobile and downstream compatibility

- No existing serializer, view, URL, or migration used by the Flutter client is modified in 3A.
- `EmployeeWorkInformation` org fields remain the source of truth until 3B (`employee/models.py:925-988`).
- `/health/` `product:"horilla"` and `API_VERSION=1` are compatibility identifiers; 3A does not change them.
- Mobile capabilities payload does not expose org permissions (`horilla_api/api_methods/base/capabilities.py:75-93`); no mobile changes are implied.
- Mobile build/contract tests remain NOT TESTED (Flutter SDK absent; Phase 4 gate).

---

## 14. Audit trail

Every first-party model inherits `HorillaModel` (`horilla/models.py:113-139`) and explicitly declares `history = HorillaAuditLog(...)` (`horilla_audit/models.py:97-106`). Upstream org models only inherit `horilla_history = AuditlogHistoryField()` (`horilla/models.py:137`) and are not in the default simple-history registry (`horilla_audit/registry.py:39-65`), so first-party history must be declared rather than assumed. Archive operations preserve history; `PROTECT` prevents silent deletion of referenced nodes.

---

## 15. Feature-level implementation and commit plan

No implementation is authorized until this document is approved. When approved, one logical commit per checkpoint, following `docs/development/git-workflow.md`:

1. `docs: finalize Phase 3A organization design` — this document.
2. `build: register hris_organization app` — settings/apps registration only; checks clean.
3. `feat: add organization base and company-scope through tables` — no concrete nodes yet.
4. `feat: add Section model with hierarchy validation` — migration + tests.
5. `feat: add Group model with protected hierarchy` — migration + tests.
6. `feat: add JobTitle model with protected hierarchy` — migration + tests.
7. `feat: add JobLevel and Grade taxonomies` — migration + tests.
8. `feat: add PositionTitleMapping compatibility bridge` — migration + tests.
9. `feat: implement organization validation service` — cycle/scope/date/concurrency checks.
10. `feat: add organization API serializers and views` — paths approved in Q-8.
11. `feat: add organization permission policy` — codenames and company-scoped object checks.
12. `test: add organization regression suite` — evidence in `docs/testing/test-results.md`.
13. `docs: document organization structure and API` — data model and API inventory updates.

Each checkpoint requires discovery → design → implementation → migration → targeted tests → regression tests → static checks → diff review → evidence/docs → commit → verification. A later checkpoint does not start while a prior one has unresolved critical defects, failed required tests, unreviewed migrations, undocumented major changes, or unrelated uncommitted work.

---

## 16. Decision status

This document is a **review draft**, not an implementation authorization. No Phase 3A models, migrations, APIs, serializers, settings entries, or frontend components exist. All ten review points from the current request are addressed in §§1–15. Reviewers are asked to resolve Q-1…Q-9 before any implementation commit is created.
