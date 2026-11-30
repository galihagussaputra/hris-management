# Business process documentation

Status: Phase 0 index; process specifications are Phase 3 deliverables.

| Process | Upstream baseline | Planned first-party work | Status |
|---|---|---|---|
| Employee lifecycle | `employee.Employee.is_active`, `EmployeeWorkInformation` mutable in place | Immutable employee identifier, effective-dated status records, sensitivity controls | NOT DESIGNED |
| Organization structure | `Company` → `Department` → `JobPosition` → `JobRole`; reporting manager on work info | Section/group, job level, grade, effective-dated assignments and hierarchy validation | NOT DESIGNED |
| Employee movement | Absent upstream | Draft → submitted → manager → HR → final approval → scheduled → effective → completed; future-dated application, documents, audit | NOT DESIGNED |
| Attendance | Upstream `attendance` module | Validate upstream rules; server-side GPS/timestamp enforcement for mobile | NOT TESTED |
| Leave | Upstream `leave` module including cancellation requests | Validate balances, overlap, half-day/multi-day rules | NOT TESTED |
| Payroll | Upstream generic payroll engine | Indonesian effective-dated rules only after authoritative source verification | NOT DESIGNED |
| Asset / recruitment / onboarding / offboarding / performance | Upstream modules exist | Gap validation, then targeted extensions | NOT TESTED |

No tax rate, contribution rate or statutory formula will be written into code or docs until its authoritative source, effective date and citation are recorded. See `docs/architecture/technical-decisions.md`, Decision 6.
