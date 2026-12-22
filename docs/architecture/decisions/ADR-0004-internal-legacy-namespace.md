# ADR-0004 — Internal Legacy Namespace Preservation

- **Status:** Accepted
- **Date:** 2026-12-22
- **Approval authority:** User (explicit instruction in session)
- **Approval date:** 2026-12-22
- **Approval scope:** Architecture policy and modernization targets for HRIS Management v1.0.0 and Phase 4C.

## Context

The codebase is a Horilla-derived Django project with deep internal coupling to the `horilla` package and `horilla_*` app labels: Django settings module (`horilla.settings`), URLConf/WSGI/ASGI (`horilla.urls`, `horilla.wsgi`, `horilla.asgi`), `AUTH_USER_MODEL=horilla_auth.HorillaUser`, 300+ migrations across apps, content types/permissions, management commands, templates/static references, and historical DB identifiers. Phase 4B already introduced external HRIS Management identity via compatibility facade without renaming internals.

## Decision

1. Preserve internal Horilla namespaces for HRIS Management v1.0.0 where required for compatibility:
   - `horilla` Python/Django project package.
   - Existing Django app labels and module paths.
   - `AUTH_USER_MODEL`.
   - Existing database tables and schema identifiers.
   - Content types and permission identifiers.
   - Existing migration dependencies and migration history.
   - Legacy environment variable fallbacks where needed.
2. External product branding remains HRIS Management.
3. Do not mass-rename internal identifiers.
4. Any future namespace migration requires a separately approved migration plan with data/content-type/permission compatibility strategy.

## Alternatives considered

- **Mass rename now**: rejected (high risk of broken migrations, auth model/content types/permissions, FK references, scripts, deployments).
- **Parallel new app labels + data migration**: rejected for v1.0.0 due complexity and risk; would require dedicated project.
- **Public rebrand only (selected)**: preserves compatibility while presenting HRIS Management externally.

## Consequences

- Internal code remains Horilla-namespaced; docs must explain this boundary.
- Lower upgrade risk and preserves DB compatibility.
- Some branding/identity work remains facade-based.

## Compatibility risks

- Renaming app labels would invalidate migration graph/content types/permissions.
- Renaming `AUTH_USER_MODEL` is effectively forbidden for existing DBs.
- Table renames risk data loss/FK mismatch and deployment downtime.
- Scripts/CI/Docker/env assumptions may break on partial renames.

## Migration or rollback requirements

- Migration: none (policy is preservation). Future namespace work needs approved plan.
- Rollback: if accidental rename occurs, revert code commit before migration/application; never attempt ad hoc DB table renames without approved plan.

## Validation requirements

- `manage.py check` and `makemigrations --check --dry-run` pass.
- Full backend suite passes.
- No migration files renamed/rewritten.
- Health/API contract remains unchanged.
- `AUTH_USER_MODEL` and app labels unchanged.

## Explicit approval evidence

User message (2026-12-22): explicit approval of ADR A-F; "ADR-0004: Preserve internal Horilla namespaces, database identifiers, AUTH_USER_MODEL, and migration history where required for compatibility."  
Constraint: do not rewrite migration history.
