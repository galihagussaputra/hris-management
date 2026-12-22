# ADR-0001 — API and Mobile Product Identity Compatibility

- **Status:** Accepted
- **Date:** 2026-12-22
- **Approval authority:** User (explicit instruction in session)
- **Approval date:** 2026-12-22
- **Approval scope:** Architecture policy and modernization targets for HRIS Management v1.0.0 and Phase 4C.

## Context

Phase 4B established HRIS Management 1.0.0 as the canonical external product identity while preserving internal Horilla compatibility. The existing health endpoint returns `{"status":"ok","product":"horilla","api":1}` and mobile/API clients may depend on that legacy product identifier and API version. A breaking rename would risk mobile bootstrap/authentication failures and incompatible deployed clients.

## Decision

1. Preserve legacy API product identity for backward compatibility: `/health/` keeps `product: "horilla"` and `api: 1`.
2. Do not remove or rename legacy API fields.
3. Keep HRIS Management as the canonical external product identity (docs/UI/branding/product metadata), not as a breaking API contract rename.
4. Additive canonical identity fields (for example `product_id`, `brand`) may be introduced only after API contract review and explicit implementation approval for that specific change.
5. Mobile clients must accept both legacy and canonical identities before any server-side deprecation.
6. No legacy-field deprecation until deployed mobile inventory and rollout approval exist.

## Alternatives considered

- **Big-bang rename** (`product:"horilla"` -> `product:"hris-management"`): rejected for deployed-client break risk.
- **Same-day backend+mobile cutover**: rejected; no deployed mobile inventory and no coordinated rollout evidence.
- **Permanent dual contract with no criteria**: rejected as unclear; deprecation may be considered later only with evidence/approval.

## Consequences

- Backend/mobile compatibility is preserved during Phase 4C.
- Product branding can evolve without breaking API contracts.
- Any future additive identity field requires contract review, tests, and rollout plan.

## Compatibility risks

- Old mobile clients may reject unknown contract changes or fail if legacy field is removed.
- Mixed-version fleets can behave inconsistently if server/client expectations diverge.
- Additive fields can still break overly strict clients; client tolerance must be verified first.

## Migration or rollback requirements

- Migration (future, not now): add additive fields only; update mobile to accept both; inventory deployed versions; then seek explicit approval before deprecation.
- Rollback: remove/disable additive field only if proven safe; never remove legacy field as rollback.

## Validation requirements

- Health endpoint contract tests must keep `product:"horilla"` and `api:1`.
- API capability/auth tests must pass.
- Mobile compatibility evidence required before any server-side identity deprecation.
- Any additive field requires targeted API tests and mobile/client smoke verification.

## Explicit approval evidence

User message (2026-12-22): "The user has explicitly approved all proposed architecture decisions ADR A–F."  
Recorded approval scope: architecture policy and modernization targets for HRIS Management v1.0.0 and Phase 4C.  
Constraint: approval does not permit breaking existing API/mobile contracts.
