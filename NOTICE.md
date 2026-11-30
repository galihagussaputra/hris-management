# NOTICE — HRIS Management

HRIS Management is a derivative work built on official upstream projects. This file consolidates attribution; it does not replace the licence texts retained in each vendored tree.

## Upstream projects

| Component | Upstream | Version / commit | Licence | Retained notices |
|---|---|---|---|---|
| Backend and web | <https://github.com/horilla/horilla-hr> | `2.4.0` / `6c15617b8297b7a6775daa6c29aefcc48b1eb29f` | LGPL-2.1 | `backend/LICENSE`, `backend/CHANGELOG.md`, `backend/SECURITY.md`, `backend/README.md`, `backend/CONTRIBUTING.md` |
| Mobile | <https://github.com/horilla/horilla-hr-mobile> | `master` / `ae33dbf70668d2176b3689ea5a0f70f4d062ba96` | LGPL-2.1 | `mobile/LICENSE`, `mobile/README.md` |

The root `LICENSE` is the identical LGPL-2.1 text used by both upstream repositories.

## First-party work

First-party extensions are dated in `UPSTREAM.md` and live primarily in `backend/hris_*`, `scripts/` and `docs/`. Upstream app boundaries, migrations, static assets and licence files are preserved.

## Third-party notices already present upstream

- Ionicons: MIT — `backend/static/images/ionicons/LICENSE`, `backend/static/build/vendor/ionicons/@stencil/core/LICENSE.md`.
- django-notifications: BSD — notice in `backend/notifications/__init__.py`.
- Python and Flutter dependency licences are tracked by their package metadata and lockfiles.

## Open attribution items

- Bundled Plus Jakarta Sans and JetBrains Mono fonts in the mobile tree have no licence notice in the upstream repository. This must be resolved before any release or distribution of compiled mobile artefacts. Tracked in `UPSTREAM.md` and `docs/security/initial-security-assessment.md`.

## Licence obligations for distribution

LGPL-2.1 requires that modified library code remain under the same licence, that notices be preserved, and that recipients receive the corresponding source. When distributing container images or APK/AAB/IPA builds, include this NOTICE, the applicable LICENSE files, the source-ref information above and the modification log in `UPSTREAM.md`.
