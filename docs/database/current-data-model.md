# Current Data Model — HRIS Management (Horilla HRMS 2.4.0 baseline)

Phase 0 evidence record. Source: actual clone at tag `2.4.0`, commit `6c15617`. Counts were produced by inspecting app packages and migrations, not from documentation.

## 1. Scale and conventions

- 37 top-level app packages have `apps.py`; 31 are listed in `horilla/settings/base.py:46-104`. `horilla_api/__init__.py:1-4` appends `geofencing` and `facedetection` at runtime, so 33 are installed in practice. Static-list absentees that remain uninstalled: `dynamic_fields`, `outlook_auth`, `pg_backup` (they still ship models or migrations).
- 243 model class definitions across those packages; 260 migration files. One model class is `Notification` from the vendored `notifications` app.
- `AUTH_USER_MODEL = "horilla_auth.HorillaUser"`; 61 migration files reference the swappable user setting (523 `settings.AUTH_USER_MODEL` occurrences), so upstream migrations must remain untouched and first-party migrations must use `settings.AUTH_USER_MODEL`.
- Common audit fields (`created_at`, `created_by`, `modified_by`, `horilla_history`, `is_active`) come from abstract `horilla.models.HorillaModel` (`horilla/models.py:107-134`). `Employee` itself does **not** inherit it.
- `DEFAULT_AUTO_FIELD = BigAutoField` (`horilla/settings/base.py:427`).
- `CACHES` is only configured when `REDIS_URL` is set; otherwise Django LocMem applies.

## 2. App → domain map

| Domain in the brief | Upstream app / models | Assessment |
|---|---|---|
| Employee profile | `employee.Employee`, `EmployeeWorkInformation`, `EmployeeBankDetails`, `EmployeeNote`, `Policy`, `DisciplinaryAction` | Reuse; add immutable unique identifier and explicit lifecycle status |
| Company | `base.Company` (only concrete Company model) | Extend with branding, do not duplicate |
| Department | `base.Department` (no parent field, M2M to Company) | Reuse; add hierarchy where required |
| Section / Group | **Absent** (auth `Group` only) | Build in first-party app |
| Job title / position | `base.JobPosition` (FK Department, M2M Company, `headcount`, `filled_count()`, `available_vacancies()`) | Reuse; separate from Job Level/Grade if those are added |
| Job role | `base.JobRole` (FK JobPosition) | Reuse |
| Job level / Grade | **Absent** | Build only if confirmed as distinct business concepts |
| Employment type | `base.EmployeeType` | Reuse (name differs from brief) |
| Work type / shift / rota / holidays | `base.WorkType`, `RotatingWorkType*`, `EmployeeShift*`, `RotatingShift*`, `Roster*`, `Holidays`, `CompanyLeaves` | Reuse |
| Reporting manager | `EmployeeWorkInformation.reporting_manager_id` self-FK | Reuse; keep separate from org hierarchy |
| Employee movement | **Absent** — no transfer/promotion/movement model anywhere | Build with workflow + effective dating |
| Attendance | `attendance`: `Attendance`, `AttendanceActivity`, `AttendanceOverTime`, `AttendanceLateComeEarlyOut`, `AttendanceRequest*`, `GraceTime`, `WorkRecords`, summaries | Reuse |
| Leave | `leave`: `LeaveType`, `LeaveTypeCondition`, `AvailableLeave`, `LeaveRequest`, `LeaveAllocationRequest`, `RestrictLeave`, settings | Reuse |
| Payroll / expense-like | `payroll`: contracts, salary structures, `Payslip`, `PayrollBatch*`, `TaxBracket`, tax packs, `Reimbursement*`, `LoanAccount`, `Encashment*`; `helpdesk.ClaimRequest` | Reuse; Indonesian rules as first-party extension |
| Asset | `asset`: `AssetCategory`, `AssetLot`, `Asset`, `AssetItem`, `AssetAssignment`, `AssetRequest`, `AssetServiceRequest`, returns/documents | Reuse |
| Recruitment | `recruitment`: `Recruitment`, `RecruitmentVacancy`, `Stage`, `Candidate`, interviews, surveys, skills, documents | Reuse (2.4.0 added Vacancy + headcount) |
| Onboarding | `onboarding`: stages/tasks, candidate stage/tasks, portal | Reuse |
| Offboarding | `offboarding`: stages, employees, tasks, resignation letters/comments/files, exit reasons | Reuse |
| Performance | `pms`: `Period`, `Objective`, `KeyResult`, `EmployeeObjective`, `EmployeeKeyResult`, feedback, meetings | Reuse |
| Helpdesk / announcements / documents / notifications | `helpdesk`, `base.Announcement*`, `horilla_documents`, vendored `notifications` | Reuse |
| Branding / theme | `horilla_theme.HorillaColorTheme`, `CompanyTheme`; `base.Company.icon` | Extend; no first-class favicon/logo/brand-name model upstream |

## 3. Key entities in detail

### `employee.Employee` — `employee/models.py:68-145`

- Identity: `badge_id`, `employee_user_id` (OneToOne `HorillaUser`), `employee_first_name`, `employee_last_name`, `employee_profile` (ImageField), unique `email`, `phone`, address/country/state/city/zip.
- Personal: `dob`, `gender`, `qualification`, `experience`, `marital_status`, `children`, emergency contact name/number/relation, `additional_info` JSON.
- Status: only `is_active` boolean. **No** lifecycle status (draft/probation/notice/resigned/terminated), no `created_at`/`updated_at`, no immutable employee ID constraint beyond unique email.
- Manager: `HorillaCompanyManager(related_company_field="employee_work_info__company_id")`.

### `employee.EmployeeWorkInformation` — `employee/models.py:912-1020`

OneToOne to Employee; holds `department_id`, `job_position_id`, `job_role_id`, `reporting_manager_id` (self-FK to Employee), `shift_id`, `work_type_id`, `employee_type_id`, `location`, `company_id`, work email/mobile, `date_joining`, `contract_end_date`, `basic_salary`, `salary_hour`, `additional_info`, `experience`, and `history = HorillaAuditLog(...)`.

Consequence: employment attributes are mutable in place. Historical audit entries exist, but there is no first-class effective-dated assignment table and no approval-controlled movement entity. This is the primary gap for the employee-movement workflow.

### `employee.EmployeeBankDetails` — `employee/models.py:1107-1139`

OneToOne to Employee with bank name, account number, branch/address and extra codes. Sensitive-field access tests must cover this model and payroll data explicitly.

### `base.Company` — `base/models.py:92-155`

Fields: `company`, `hq`, `address`, `country`, `state`, `city`, `zip`, `icon = FileField(upload_to=upload_path, null=True)`, `date_format`, `time_format`; `unique_together = ["company", "address"]`. `Company.icon` is currently used for both logo and favicon.

### Org hierarchy — `base/models.py`

- `Company` → `Department` (`:213-301`) via M2M `company_id`; no parent/child Department field.
- `Department` → `JobPosition` (`:304-406`) via FK; `JobPosition` → `JobRole` (`:409-432`) via FK.
- `JobPosition` has `headcount` and vacancy helpers; 2.4.0 added `base/0022_jobposition_headcount.py`.
- `EmployeeType` (`:787+`) is the employment-type taxonomy.
- Reporting hierarchy is a separate field on `EmployeeWorkInformation`; it must not be conflated with the functional hierarchy.

### Theme — `horilla_theme/models.py`

- `HorillaColorTheme` (`:424-580`): name, description, 26 hex color fields across primary/dark/secondary ramps, `is_default` with enforced uniqueness; 13 preset themes seeded by post_migrate signal and `create_default_themes` command.
- `CompanyTheme` (`:583-641`): FK to theme and FK to `base.Company`, `get_theme_for_company()`. Only two migrations (initial + `is_active` alter).
- Absent: logo variants, favicon, brand/application names, login background, email logo.

## 4. Migration baseline

Latest migration per app (selected; full inventory was checked during audit):

| App | Count | Latest |
|---|---:|---|
| base | 22 | `0022_jobposition_headcount.py` |
| employee | 9 | `0009_alter_actiontype_is_active_and_more.py` |
| attendance | 13 | `0013_alter_attendanceconflictresolution_resolution.py` |
| leave | 12 | `0012_leavetype_carryforward_expiry_method_and_more.py` |
| payroll | 16 | `0016_alter_payrollbatch_status_payadjustment.py` |
| recruitment | 15 | `0015_recruitmentvacancy.py` |
| offboarding | 7 | `0007_resignationfile_and_more.py` |
| onboarding | 3 | `0003_alter_candidatestage_is_active_and_more.py` |
| asset | 12 | `0012_alter_asset_is_active_and_more.py` |
| pms | 7 | `0007_alter_bonuspointsetting_is_active_and_more.py` |
| horilla_theme | 2 | `0002_alter_companytheme_is_active_and_more.py` |
| horilla_tour | 86 | `0088_alter_tour_is_active_alter_tourprogress_is_active_and_more.py` |

Rules for this project:

1. Never edit an existing upstream migration.
2. First-party apps get their own migration series (`hris_branding.0001_initial`, etc.).
3. Changing an upstream model requires a new migration in that same upstream app (documented as a compatibility patch), or preferably a first-party model linked by OneToOne/FK.
4. Run `python manage.py makemigrations --check --dry-run` in CI to prove no model drift.

## 5. Gap-to-entity plan

| Requirement | Baseline | Planned first-party entity |
|---|---|---|
| Branding fields and assets | `Company.icon`, `CompanyTheme` only | `BrandingProfile` (OneToOne Company), `BrandingAsset` (typed, versioned), derived `FaviconVariant` (generated, not user-edited) |
| Employee identifier | `badge_id` nullable, no unique constraint, email unique | immutable `employee_id` with DB unique constraint + backfill migration; keep `badge_id` for compatibility |
| Lifecycle status | `is_active` | effective-dated `EmploymentStatusRecord` or status field with history; final design after service audit |
| Org hierarchy | Company/Department/JobPosition/JobRole | `OrgUnit` (Section/Group), `JobLevel`, `Grade`, `OrgAssignmentHistory` |
| Employee movement | none | `EmployeeMovement` (state machine, previous/new values, effective date, approvals, documents) |
| Indonesian payroll rules | generic tax packs | effective-dated `IdPayrollRuleSet` with verified citations; no hardcoded statutory values |

## 6. Diagrams

ER diagrams for first-party entities will be added to `docs/database/erd.md` as each app is implemented; this document records the baseline only. No relationship is documented here without a source line reference.
