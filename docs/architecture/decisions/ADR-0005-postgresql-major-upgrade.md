# ADR-0005 — PostgreSQL Major Upgrade Rehearsal and Target

- **Status:** Accepted (conditional)
- **Date:** 2026-12-22
- **Approval authority:** User (explicit instruction in session)
- **Approval date:** 2026-12-22
- **Approval scope:** Architecture policy and modernization targets for HRIS Management v1.0.0 and Phase 4C.

## Context

Current baseline is PostgreSQL 16.16 (`postgres:16-alpine` in dev Compose; production overlay uses same base service image). Backup/restore automation scripts are not present in `infrastructure/scripts/` (only nginx config exists). The project has no rehearsed PostgreSQL 19 migration evidence in-repo.

Official version verification (2026-12-22):
- PostgreSQL 19.0 released 2026-11-19 (PostgreSQL release notes / announcement / versioning page). Current minor 19.0, supported.

## Decision

1. Approve **PostgreSQL 19.0** as the target major version for HRIS Management modernization, **conditional on successful isolated rehearsal, backup/restore validation, and rollback verification**.
2. Keep PostgreSQL 16 as the existing baseline until rehearsal passes.
3. Mandatory rehearsal requirements:
   - isolated PostgreSQL 19 environment (separate Compose project/name/volume);
   - new database volume (never mount PG16 data volume into PG19);
   - verified pre-upgrade backup;
   - full dump/restore or another officially supported major-upgrade procedure;
   - schema and row-count comparison;
   - foreign-key, index, sequence, constraint, and migration verification;
   - application tests;
   - backup/restore verification on PostgreSQL 19;
   - documented rollback to untouched PostgreSQL 16 environment.
4. Do not perform production database migration during this phase.

## Alternatives considered

- **Direct in-place upgrade on existing volume**: rejected (unsafe/unsupported for major version data dir).
- **Stay on PG16 indefinitely**: rejected as target decision, but PG16 remains baseline/rollback.
- **pg_upgrade without disposable rehearsal evidence**: rejected for this phase.

## Consequences

- Requires rehearsal environment and evidence capture.
- May require SQL/driver/config compatibility checks.
- Delays cutover until evidence exists.

## Compatibility risks

- Dump/restore incompatibilities or extension issues.
- Planner/behavior differences affecting queries.
- Sequence/index/constraint drift after restore.
- Application/driver assumptions.
- Operational risk if rollback is not rehearsed.

## Migration or rollback requirements

- Migration (rehearsal): backup from PG16 -> restore into fresh PG19 -> validate -> record evidence.
- Rollback: keep PG16 volume untouched; switch app config back to PG16; do not discard PG16 backup/volume until post-cutover stability window (future, approved).
- Production migration explicitly out of scope now.

## Validation requirements

- `psql --version` shows 19.0 in rehearsal.
- Django `check`, `migrate --plan`/migration state verification, full test suite pass against PG19.
- Data integrity checks: table counts/row counts, key constraints, sequences, migration records.
- Backup/restore on PG19 succeeds.
- Rollback drill to PG16 documented and successful.

## Explicit approval evidence

User message (2026-12-22): explicit approval of ADR A-F; "ADR-0005: PostgreSQL 19.0 is the approved target, conditional on successful isolated rehearsal, backup/restore validation, and rollback verification."  
Constraint: approval does not permit production database migration.
