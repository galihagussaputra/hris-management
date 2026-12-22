# ADR-0003 — Dependency Modernization Strategy

- **Status:** Accepted
- **Date:** 2026-12-22
- **Approval authority:** User (explicit instruction in session)
- **Approval date:** 2026-12-22
- **Approval scope:** Architecture policy and modernization targets for HRIS Management v1.0.0 and Phase 4C.

## Context

`backend/requirements.txt` pins a Django 5.2-era stack with mixed exact/ranged versions. Current installed packages (Docker web image, 2026-12-22) include Django 5.2.19, DRF 3.18.3, SimpleJWT 5.5.1, drf-yasg 1.21.15, django-apscheduler 0.7.0, django-import-export 4.4.1, django-model-utils 5.0.0, django-storages 1.14.6, swapper 1.5.0, django-redis 5.4.0, spacy 3.8.18/en_core_web_sm 3.8.0, psycopg2-binary 2.9.13, etc. Phase 4C requires Python 3.14 and Django 6.1 compatibility assessment before upgrades.

## Decision

1. Remediate dependencies in isolated groups; no bulk unreviewed upgrades.
2. Preserve functionality and API behavior.
3. Inspect runtime imports and actual usage, not only package classifiers.
4. Replace abandoned or incompatible packages only after identifying migration alternatives and regression coverage.
5. Maintain a dependency compatibility matrix (Phase 4C.0 deliverable).
6. Every replacement requires regression tests and rollback notes.
7. Particular attention (non-exhaustive): django-apscheduler, drf-yasg, djangorestframework-simplejwt, django-import-export, django-model-utils, django-redis, django-storages, swapper, spaCy and its language model.

## Alternatives considered

- **Bulk upgrade to latest**: rejected due high regression/migration risk.
- **Freeze forever**: rejected; blocks Python/Django modernization and security maintenance.
- **Replace blockers without tests**: rejected.

## Consequences

- More commits and validation cycles, but lower regression risk.
- Some packages may require code adaptations or replacement libraries.
- May require temporary pins/constraints to keep resolver stable.

## Compatibility risks

- Django 6.1 / Python 3.14 metadata gaps or runtime incompatibilities.
- API schema/auth behavior changes (drf-yasg/simplejwt).
- Scheduler/storage/import/export behavior drift.
- Native wheel availability and system-library changes.
- Silent transitive dependency conflicts.

## Migration or rollback requirements

- Migration: Phase 4C.0 matrix first; then per-group upgrade with tests; commit per logical group.
- Rollback: revert the specific group commit; retain previous lock/pin/image; no mixed-group rollback.

## Validation requirements

- For each group: targeted tests, `manage.py check`, migration drift check where relevant, then full backend suite.
- Dependency report includes installed version, target, support evidence, usage locations, risk, action.
- No full-suite regression without explicit approved exception.

## Explicit approval evidence

User message (2026-12-22): explicit approval of ADR A-F; "ADR-0003: Dependency remediation must be staged and independently validated."  
Constraint: do not bypass dependency compatibility or test gates.
