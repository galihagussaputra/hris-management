# Architecture Decision Records — HRIS Management

This directory contains Phase 4 architecture decisions for HRIS Management v1.0.0.

## Status rules

- **Accepted**: explicitly approved by the user in the recorded conversation context.
- **Proposed**: recommendation only; not approved.
- **Blocked**: cannot be completed without external evidence/approval.
- **Superseded**: replaced by a later ADR.

## Index

| ADR | Title | Status | Approval |
|---|---|---|---|
| [ADR-0001](ADR-0001-api-mobile-product-identity.md) | API and Mobile Product Identity Compatibility | Accepted | User, 2026-12-22 |
| [ADR-0002](ADR-0002-python-runtime.md) | Python Runtime Target | Accepted | User, 2026-12-22 |
| [ADR-0003](ADR-0003-dependency-modernization.md) | Dependency Modernization Strategy | Accepted | User, 2026-12-22 |
| [ADR-0004](ADR-0004-internal-legacy-namespace.md) | Internal Legacy Namespace Preservation | Accepted | User, 2026-12-22 |
| [ADR-0005](ADR-0005-postgresql-major-upgrade.md) | PostgreSQL Major Upgrade Rehearsal and Target | Accepted (conditional) | User, 2026-12-22 |
| [ADR-0006](ADR-0006-legal-and-third-party-attribution.md) | Legal and Third-Party Attribution Boundary | Accepted | User, 2026-12-22 |

## Approval evidence (2026-12-22)

User instruction in this session:

> "The user has explicitly approved all proposed architecture decisions ADR A–F."  
> Scope: "Architecture policy and modernization targets for HRIS Management v1.0.0 and Phase 4C."  
> Constraints: approval does not permit production DB migration, breaking API/mobile contracts, migration-history rewrite, legal-attribution removal, or bypassing dependency compatibility/test gates.

## Related reports

- `docs/analysis/phase-4a-standalone-modernization-audit.md`
- `docs/analysis/phase-4a1-readiness-remediation.md`
- `docs/analysis/phase-4a2-final-readiness-and-architecture-decisions.md`
- `docs/analysis/phase-4a3-baseline-stabilization.md`
- `docs/analysis/phase-4b-standalone-product-identity.md`
- `docs/analysis/phase-4c0-stack-compatibility-assessment.md`
- `docs/analysis/phase-4c-progress.md`
