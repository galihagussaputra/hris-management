# ADR-0006 — Legal and Third-Party Attribution Boundary

- **Status:** Accepted
- **Date:** 2026-12-22
- **Approval authority:** User (explicit instruction in session)
- **Approval date:** 2026-12-22
- **Approval scope:** Architecture policy and modernization targets for HRIS Management v1.0.0 and Phase 4C.

## Context

HRIS Management is based on Horilla upstream projects and includes third-party code/assets. The repository contains `LICENSE`, `NOTICE.md`, `UPSTREAM.md`, and attribution-sensitive files/history. Phase 4B rebranded limited user-facing surfaces to HRIS Management while preserving legal attribution.

## Decision

1. Preserve `LICENSE`, `NOTICE.md`, `UPSTREAM.md`, and required copyright/attribution notices.
2. Rebrand only permitted product-facing identity surfaces.
3. Do not remove upstream legal attribution.
4. Verify Plus Jakarta Sans and JetBrains Mono font license evidence before distributing compiled artifacts.
5. Record third-party asset licenses and redistribution requirements.

## Alternatives considered

- **Remove Horilla attribution for standalone branding**: rejected (legal/compliance risk).
- **Mass string replacement across repo**: rejected (breaks legal/runtime/migration references).
- **Controlled branding with preserved attribution (selected)**: accepted.

## Consequences

- HRIS Management can be positioned as product identity while remaining compliant with attribution obligations.
- Some historical/upstream references remain by design.
- Font distribution may be blocked pending license evidence.

## Compatibility risks

- Over-broad rebranding can break code/migrations/contracts.
- Missing attribution/license evidence creates redistribution/legal risk.
- Font assets may have incompatible or undocumented redistribution terms.

## Migration or rollback requirements

- Migration: maintain attribution inventory; only touch approved branding surfaces.
- Rollback: restore any accidentally modified legal notice from git history in a new corrective commit (no history rewrite).

## Validation requirements

- Legal files unchanged unless explicitly approved.
- Rebranding commits exclude LICENSE/NOTICE/UPSTREAM/third-party notices.
- Font license evidence recorded before artifact distribution.
- Phase reports must not claim legal compliance where evidence is missing.

## Explicit approval evidence

User message (2026-12-22): explicit approval of ADR A-F; "ADR-0006: Preserve upstream legal attribution and notices; verify font licenses before distribution."  
Constraint: approval does not permit removing legal attribution.
