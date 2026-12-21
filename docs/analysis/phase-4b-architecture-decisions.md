# Phase 4B — Architecture Decision Record

**Status:** B0 decision record for the authorized Phase 4B scope.  
**Date:** 2026-12-21.  
**Repository:** `/mnt/d/docker/hris-management`.  
**Authority:** The user's Phase 4B task instruction, plus `docs/analysis/phase-4a-standalone-modernization-audit.md`, `phase-4a1-readiness-remediation.md`, `phase-4a2-final-readiness-and-architecture-decisions.md`, and `phase-4a3-baseline-stabilization.md`.  
**Pre-Phase-4B baseline:** `main` @ `c0b0e0e82d63e5c7eebca4f6ac52352c62b61510` after the two grouping commits (`f1107e49` -> `c0b0e0e8` -> `a2ef3135`).

> Approval rule: a decision is recorded as **APPROVED** only when the user's Phase 4B instruction explicitly grants it. Audit recommendations remain **PROPOSED**. Work not granted in this task is **PENDING / NOT APPROVED** and is not implemented.

---

## 1. Approved by the user for Phase 4B

| ID | Decision | Approved scope | Implementation consequence |
|---|---|---|---|
| P0 | Start Phase 4B | Standalone HRIS Management product identity only. | B0/B1/B4 implementation is authorized. No Phase 4C+ work is authorized. |
| P1 | External product identity | The product is **HRIS Management**, version **1.0.0**, for user-facing identity and product metadata. | Introduce one centralized product/version facade; update approved external surfaces only. |
| P2 | Internal namespace preservation | Preserve `horilla` Django project package, `DJANGO_SETTINGS_MODULE`, `ROOT_URLCONF`, `WSGI_APPLICATION`, `horilla_*` app labels, DB tables/content types, `AUTH_USER_MODEL="horilla_auth.HorillaUser"`, migrations, permission identifiers, API version, and mobile auth compatibility. | No internal rename, migration edit, app-label change, or auth-model change. Legacy modules may re-export HRIS product metadata. |
| P3 | API/mobile compatibility preservation | Keep existing `product: "horilla"` and `api: 1` behavior unchanged. Do not deprecate the legacy field. | No health-contract value change; no mobile identity/auth change; no deployed-client cutover. |
| P4 | Legal boundary | Preserve legal notices and upstream attribution. Do not perform a mass replacement of every `Horilla` occurrence. | LICENSE/NOTICE/UPSTREAM/copyright/third-party notices remain untouched. Only clearly user-facing branding is changed. |
| P5 | Validation boundary | Run targeted tests, module suites, Django checks, migration drift check, full backend suite, and report only verification actually performed. | Evidence and exact exit codes are recorded in the Phase 4B final report. |

---

## 2. Proposed by the audit but not approved for implementation here

| Prior ADR | Proposal | Status in Phase 4B | Why deferred |
|---|---|---|---|
| A | Additive API fields `product_id: "hris-management"` / `brand: "HRIS Management"`, later opt-in and deprecation stages. | **PROPOSED — PENDING** | The user instructed not to implement mobile identity changes without an approved architecture decision and scope, and provided no deployed-client inventory or deprecation approval. B2 is therefore not implemented. |
| B | Python 3.14.x target after dependency remediation. | **EXCLUDED from Phase 4B** | Python upgrades are explicitly excluded. |
| C | Staged dependency upgrades for Django 6.1 compatibility. | **EXCLUDED from Phase 4B** | Dependency replacement/bulk upgrades are explicitly excluded. |
| E | PostgreSQL 19 rehearsal and later cutover. | **EXCLUDED from Phase 4B** | PostgreSQL major upgrades are explicitly excluded. |
| F (remaining item) | Resolve bundled-font license evidence before v1.0.0 distribution. | **PENDING** | Legal/license evidence was not supplied; notices remain unchanged. This does not block identity facade work, but it remains an outstanding release risk. |
| B3 | Canonical `HRIS_*` environment names with legacy `HORILLA_*` fallback. | **PENDING — NOT APPROVED** | Marked "if approved" in the task; no explicit approval was granted. No Compose/CI/deployment environment behavior is changed. |
| Mobile B5/B6 | New mobile clients accept canonical identity / later deprecation. | **PENDING — NOT APPROVED** | Explicitly excluded from this task. No mobile source is modified for identity. |

---

## 3. Approved implementation sequence for this task

| Step | Scope | Approved? | Result boundary |
|---|---|---|---|
| B0 | This decision record | Yes | Clearly separates approved, proposed, pending, excluded. |
| B1 | Central product/version facade with legacy compatibility re-export | Yes | Single source for HRIS Management 1.0.0; internal `horilla.__version__` compatibility retained. |
| B2 | Additive API identity fields | No | Not implemented; blocked by pending ADR A / mobile scope approval. |
| B3 | Environment variable aliases | No | Not implemented; pending explicit approval. |
| B4 | Approved user-facing branding only | Yes | Browser title, login/dashboard/error surfaces, product metadata/docs where safe; legal notices untouched. |

---

## 4. Consequences of the approved decisions

1. The product-facing identity becomes **HRIS Management 1.0.0** without changing migration-sensitive or runtime-contract identifiers.
2. Existing mobile clients continue to see the same `product: "horilla"` and `api: 1` bootstrap values.
3. Legacy imports such as `horilla.__version__` remain functional and delegate to the HRIS facade.
4. Legal attribution and historical notices remain byte-stable.
5. No dependency, Django, Python, PostgreSQL, Docker branding, environment-name, migration, schema, or mobile package identity change is part of Phase 4B.
6. Unsupported ADR items are not silently converted into approvals; they remain visible as pending decisions in the final report.

---

## 5. Stop conditions observed

- No API product field was changed.
- No mobile source was changed for identity.
- No environment aliases were introduced.
- No migration or schema change was introduced.
- No dependency/version-file change was introduced.
- No push, reset, clean, restore, stash, rebase, amend, squash, or force-push was performed.
