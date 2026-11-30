# Upstream provenance — HRIS Management

This monorepository vendors the official Horilla projects as its technical foundation. Upstream code is retained with its original module layout, migrations, static assets and licence files. All first-party changes are marked with dated notices and tracked separately in Git history.

## Backend and web

| Item | Value |
|---|---|
| Upstream | <https://github.com/horilla/horilla-hr> |
| Version / ref | `2.4.0` (tag), `horilla/__version__.py` reports `2.4.0`, `API_VERSION = 1` |
| Commit | `6c15617b8297b7a6775daa6c29aefcc48b1eb29f` |
| Commit date | 2026-11-10 |
| Vendored into | `backend/` |
| Licence | LGPL-2.1 — `backend/LICENSE` |
| Upstream notices | `backend/CHANGELOG.md`, `backend/SECURITY.md`, `backend/README.md`, `backend/CONTRIBUTING.md`, third-party notices under `backend/static/` |
| Known third-party licences | Ionicons MIT (`static/images/ionicons/LICENSE`, `static/build/vendor/ionicons/@stencil/core/LICENSE.md`), vendored django-notifications BSD (`notifications/__init__.py`) |

## Mobile

| Item | Value |
|---|---|
| Upstream | <https://github.com/horilla/horilla-hr-mobile> |
| Branch | `master` |
| Commit | `ae33dbf70668d2176b3689ea5a0f70f4d062ba96` |
| Commit date | 2026-10-28 |
| Vendored into | `mobile/horilla_mobile/` (upstream repository README and licence retained in `mobile/`) |
| Licence | LGPL-2.1 — `mobile/LICENSE` |
| Toolchain | Dart `^3.9.0`, Flutter 3.47.5 pinned in upstream CI |
| Open licensing item | Bundled Plus Jakarta Sans / JetBrains Mono fonts have **no licence notice in the upstream repository**; resolve before app store release |

## Modification policy

1. Keep upstream files byte-identical wherever possible; put first-party code in `backend/hris_*` apps and clearly scoped additions in `mobile/horilla_mobile/lib/hris_*` or documented edits.
2. When an upstream file must be changed, add a dated comment such as `# HRIS Management (2026-11-27): <reason>` and record it here.
3. Never edit upstream migrations. New schema changes live in first-party migrations or documented new upstream migrations.
4. On upstream upgrade: re-run the Phase 0 audit, compare API contracts, re-run all tests, then update this file with the new ref/date and a change summary.

## Modification log

| Date | Area | Change | Reason |
|---|---|---|---|
| 2026-11-27 | repository root | Vendored backend 2.4.0 and mobile master unchanged | Phase 1 foundation; see `docs/architecture/technical-decisions.md` |
| 2026-11-27 | `backend/horilla/settings/local_settings.py` | Populated Horilla's client-override stub with `Asia/Jakarta`, Bahasa Indonesia, explicit CORS origins and first-party `hris_branding` app | Upstream provides this file specifically for client overrides; no core settings file was edited |
| 2026-11-27 | `backend/hris_branding/` | Added empty first-party app skeleton (init, AppConfig, README) | Phase 1 boundary for Phase 2 branding work; no upstream app code modified |
| 2026-11-30 | `backend/hris_branding/` | Implemented full branding app: `models.py`, `validators.py`, `services.py`, `forms.py`, `admin.py`, `views.py`, `api_views.py`, `serializers.py`, `context_processors.py`, `urls.py`, templates, migration `0001_initial.py` and 15 tests | Phase 2 dynamic branding: safe upload validation, generated 16/32/48 + Apple Touch + ICO variants, cache-busted URLs, preview/reset in admin and Settings, public v1 config endpoint. No upstream app code modified. |
| 2026-11-30 | `backend/horilla/settings/local_settings.py` | Registered branding context processor and added `WHITE_LABELLING`, `HRIS_BRANDING_DEFAULT_NAME`, `HRIS_BRANDING_DEFAULT_COLOR` settings | Upstream override stub; no core settings file edited |
| 2026-11-30 | 34 upstream HTML templates (see list below) | Replaced duplicated favicon/`theme-color`/`msapplication-TileColor` tags with `{% include "hris_branding/branding_head.html" %}` via `scripts/normalize_branding_templates.py` | Mandatory requirement: one centralized branding head, no competing hardcoded template URLs. Reproducible script records every edit; each file carries a dated notice. |
| 2026-11-30 | `backend/templates/settings.html` | Added permission-gated **Company Branding** link under Settings | Settings UI entry point for the new branding page; no upstream link removed |
| 2026-11-30 | `backend/static/hris_branding/favicon-48x48.png` | Added first-party 48×48 default favicon derived from upstream `static/favicons/android-chrome-192x192.png` | Required 48×48 variant with no upstream source file |
| 2026-11-30 | `docs/api/route-inventory.tsv` | Regenerated: 696 route rows (was 695), now includes `api/v1/branding/config/` | Reflects the first-party API route; canonical `/api/v1/` has 344 rows |
| 2026-11-30 | `backend/base/views.py` | Added the first-party `hris_branding/` directory to `protected_media`'s narrowly scoped `public_media_prefixes` tuple, with a dated comment | Runtime verification showed generated favicons/logos returned 302 for anonymous login and 404 for signed-in users because the first-party upload directory was not in either access list. All files in this directory come from the validated branding pipeline; active SVG types are still forced to download. Two regression tests added in `hris_branding/tests/test_view_helpers.py`. |

### Templates normalized for centralized branding

`base/templates/base/auth/two_factor_auth.html`;
`horilla_theme/templates/`: `candidate/application_form.html`, `forgot_password.html`, `index.html`, `initialize_database/horilla_user.html`, `login.html`, `onboarding/employee_bank_details.html`, `onboarding/employee_creation.html`, `onboarding/profile_view.html`, `onboarding/user_creation.html`, `onboarding/welcome_aboard.html`, `recruitment/open_recruitments.html`, `reset_password.html`;
`onboarding/templates/onboarding/`: `employee_bank_details.html`, `employee_creation.html`, `profile_view.html`, `user_creation.html`, `welcome_aboard.html`;
`recruitment/templates/`: `candidate/application_form_component.html`, `candidate/candidate_self_tracking.html`, `candidate/self_login.html`, `candidate/success.html`, `recruitment/open_recruitments.html`, `survey/candidate_survey_form.html`;
`templates/`: `403.html`, `404.html`, `405.html`, `forgot_password.html`, `index.html`, `initialize_database/horilla_user.html`, `login.html`, `no_perm.html`, `reset_password.html`, `reset_send.html`.

Three vendored Ionicons dev-server HTML files were initially touched by the normalizer and were restored byte-for-byte from upstream commit `6c15617b8297b7a6775daa6c29aefcc48b1eb29f`; `scripts/normalize_branding_templates.py` now skips all paths under `static/`.
