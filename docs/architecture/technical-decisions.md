# Technical Decisions — HRIS Management

Status: **Accepted for Phase 1 implementation.** Build and runtime gates (migrations on clean PostgreSQL, full test suite, mobile toolchain) remain explicitly NOT TESTED until executed; see `docs/testing/test-results.md`.
Date: 2026-11-27

## Context

HRIS Management is built on two official upstream projects:

| Component | Repository | Selected ref | Commit | Date |
|---|---|---|---|---|
| Backend + web | `horilla/horilla-hr` | tag `2.4.0` (identical to branch `2.0` HEAD) | `6c15617b8297b7a6775daa6c29aefcc48b1eb29f` | 2026-11-10 |
| Mobile | `horilla/horilla-hr-mobile` | branch `master` (contains merge of `fix/hr-2.2.0-alignment`) | `ae33dbf70668d2176b3689ea5a0f70f4d062ba96` | 2026-10-28 |

Selection rationale:

- `2.4.0` is the newest non-prerelease backend tag and includes security fixes released in 2.3.0, 2.3.1 and 2.4.0. Earlier 2.x releases have publicly documented high-severity findings; starting from an older tag would import known vulnerabilities.
- Mobile `master` is the maintained ground-up rewrite; `1.0.3` / `v1-legacy` is the previous generation and `feat/v2-rewrite` is an older feature branch whose latest commit (2026-09-25) predates `master`.
- Mobile `master` explicitly declares compatibility with "Horilla HR 2.0 or later" and uses defensive parsing plus fallbacks for older servers. Compatibility with the backend REST API therefore needs **contract verification**, not an assumption.

## Decision 1 — Preserve the upstream Django layout

**Decision:** vendor the Horilla 2.4.0 tree into `backend/` with its original importable app modules at the top level (`base/`, `employee/`, `attendance/`, `leave/`, `payroll/`, `horilla/settings/`, `horilla_api/`, ...). Do **not** move the apps under `backend/apps/`.

**Reason:** upstream code imports apps by their original module names (`from base.models import Company`, `from employee.models import Employee`, `horilla.settings.*`, app labels such as `base`, `employee`). Horilla's model Meta, migrations, template tags, menu discovery, permission codenames and settings reference those labels. Re-homing the modules would require broad import rewrites and would invalidate upstream migration history. The prompt's `backend/apps/` layout is a target suggestion, not a requirement to break application discovery.

**Consequences:** the monorepo structure is:

```text
hris-management/
├── backend/          # vendored Horilla 2.4.0 + first-party extensions
├── mobile/           # vendored Horilla mobile master + first-party changes
├── infrastructure/   # compose, nginx, scripts, deployment assets
├── docs/
├── scripts/
├── .github/
└── README.md
```

Upstream `LICENSE`, `CHANGELOG.md`, `SECURITY.md`, `requirements.txt`, migrations and static assets stay in their original locations. Provenance is recorded in `docs/architecture/initial-assessment.md` and an `UPSTREAM.md` inventory.

## Decision 2 — Separate first-party code from core framework code

**Decision:** implement HRIS-specific extensions in dedicated first-party Django app(s), prefixed `hris_*`, added at the end of `INSTALLED_APPS`. Never edit upstream model files, migrations or business services unless a documented compatibility fix is required; put such fixes in a small, documented patch layer.

Initial first-party app:

- `backend/hris_branding/` — company branding, dynamic favicon/logo/theme configuration, centralized branding service, validation and cache invalidation.

Planned later (subject to gap confirmation in Phase 0):

- `backend/hris_organization/` — Section, Group, Job Level, Grade, Position, effective-dated org assignments and hierarchy validation that upstream does not provide.
- `backend/hris_movement/` — structured employee movement workflow with future-dated effective application.
- `backend/hris_id/` or additions to `hris_organization` — a guaranteed unique, immutable employee identifier if upstream `badge_id` proves insufficient.

**Reason:** satisfies "clear separation between core framework code and company-specific customizations", keeps upstream upgrades tractable, and avoids rewriting functional Horilla modules.

## Decision 3 — Centralized branding service, not per-template favicon markup

Observation: upstream already renders `white_label_company.icon` as an icon in many templates, but:

- it is gated on `WHITE_LABELLING`, which defaults to `False` (`horilla/settings/base.py:451`);
- the favicon markup is repeated in many templates with slightly different variables (`white_label_company.icon`, `hq_company.icon`, `tracking_company.icon`, `company.icon`) and static fallbacks;
- only 16x16 and 32x32 PNG links plus an Apple touch icon are emitted; no 48x48, no dynamic theme color, no variant generation, no safe SVG policy, no reset-to-default, no cache-busting contract;
- `Company.icon` is an unvalidated `FileField` at the model layer, and `CompanyForm.validate_image()` permits `.svg` based on extension only (`base/forms.py:745-761`).

**Decision:** introduce one `hris_branding` service that resolves a single branding snapshot (company name, application name, all logo variants, favicon set, colors, cache-busting version) and expose it to every template through one context processor and one template tag include. Upstream per-template icon markup will be replaced by that shared include where it is user-visible, rather than adding a second competing mechanism.

Favicon requirements to implement in Phase 2: ICO/PNG/SVG upload with MIME + extension + size + dimension validation and SVG sanitization; generated 16/32/48 PNG variants and Apple touch icon; cache-busted URLs derived from asset version; dynamic `theme-color`; reset-to-default; previews; integration tests covering login, authenticated pages, reload, logout/login and restart.

**Reason:** mandatory product requirement; avoids hardcoding URLs in individual templates and avoids duplicate configuration records (extend `base.Company` / `horilla_theme.CompanyTheme` rather than cloning them).

## Decision 4 — Use upstream authentication, extend hardening

Upstream already provides SimpleJWT (60-minute access, 30-day rotating refresh, blacklist and password-revoke checks), DRF throttling, django-axes, tenant-scoped JWT authentication and Swagger through `drf_yasg`. Reuse these rather than introducing a parallel auth stack.

Hardening to add at deployment level: override insecure development defaults (`DEBUG=True`, `SECRET_KEY="django-insecure-default-key"`, `ALLOWED_HOSTS=["*"]` in `horilla/settings/base.py:20-36`) through environment-specific settings and `.env`; enforce HTTPS/HSTS/secure cookies in production; keep the nginx login rate limit from upstream's production compose configuration.

## Decision 5 — Mobile compatibility is verified, not assumed

Mobile `master` targets backend 2.2.0 semantics (two-step leave cancellation, object-level errors, server-version checks). Backend 2.4.0 is newer. Phase 4 will:

1. extract the mobile client's API paths and expected payload shapes;
2. extract backend `/api/v1/` routes and serializers;
3. run contract tests against a live backend for every mobile feature;
4. fix mismatches either in the mobile layer (parsing) or in a documented `hris_*` API adapter — never by weakening backend validation.

Until those tests pass, mobile/backend compatibility status is **NOT TESTED**.

## Decision 6 — Indonesian payroll is a configurable extension with verified rules only

Horilla 2.4.0 payroll is retained as the base engine. Indonesian rules (PPh 21/TER, PTKP, BPJS Kesehatan, BPJS Ketenagakerjaan components, THR, final settlement) will be introduced as an effective-dated, configurable rule module. No tax formula, threshold or contribution rate will be coded until it is verified against an authoritative source and recorded with its effective date and citation in `docs/business-process/payroll-workflow.md`.

Authoritative starting sources identified in Phase 0:

- DJP: PMK 168/2023 and PER-11/PJ/2025 guidance, TER categories and PTKP table — <https://pajak.go.id/id/pmk-168-tahun-2023-pph-pasal-21-ter>, <https://kalkulator.pajak.go.id/>.
- BPJS Kesehatan: official iuran and kelas rawat information — <https://bpjs-kesehatan.go.id/iuran>.

Separate authoritative verification is still required for BPJS Ketenagakerjaan rates/JKK/JKM/JHT/JP/JKP and THR rules (e.g. Permenaker/PP regulations) before implementation.

## Decision 7 — Test evidence gates every claim

No feature is recorded as PASS without an executed, reproducible test command and recorded output. Where tooling is unavailable in the build environment (for example Flutter is not installed at the time of this audit), the gate is recorded as **NOT TESTED** with the exact blocker, not as a pass.

## Open decisions (to close in Phase 1/2)

- Exact first-party app list for Phase 3 (`hris_organization`, `hris_movement`, employee identifier/status) after the gap audit. The gaps are confirmed; model design remains to be specified per workflow.
- `COMPANY_SCOPED_PERMISSIONS` remains at upstream default **True**; keep it unless a documented tenant requirement says otherwise.
- Static/media serving topology: nginx serves `/static/` from the shared volume; Django's protected view serves `/media/` and nginx never aliases it. WhiteNoise remains the in-image fallback.
- CI runner image versions: Python 3.12 (matches upstream) and Flutter 3.47.5 stable (matches upstream mobile CI).
