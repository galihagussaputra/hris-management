# HRIS Management

HRIS Management 1.0.0 is an enterprise Human Resource Information System based on the official Horilla HRMS and Horilla HR Mobile projects.

Repository: <https://github.com/galihagussaputra/hris-management.git> (primary branch `main`).

> Status: Phase 0 and Phase 1 complete; Phase 2 dynamic branding implemented, unit/API tested and verified at runtime (clean database, health/readiness, branding API, restart persistence and backup/restore drill). Design-system tokens, the full browser walkthrough, Flutter checks and later phases remain open or NOT TESTED in `docs/testing/test-results.md`. Only capabilities with recorded test evidence are described as complete.

## Repository layout

```text
backend/         HRIS Management Django/web application (based on Horilla 2.4.0) + first-party hris_* extensions
mobile/          Horilla HR Mobile (Flutter) application
infrastructure/ Docker, nginx, scripts and deployment assets
docs/            Architecture, database, API, business process, security, testing, deployment
scripts/         Developer utilities
```

Upstream versions, licences and modification policy: [UPSTREAM.md](UPSTREAM.md).

## Foundations

- Backend: Django 5.2, Django REST Framework, SimpleJWT, PostgreSQL, Redis, APScheduler, Gunicorn, nginx.
- Mobile: Flutter 3.47 / Dart 3.9, Riverpod 3, go_router 16, Dio 5, flutter_secure_storage.
- Standards: API version `/api/v1/`, timezone default `Asia/Jakarta`, default locale Bahasa Indonesia with English available.

## Dynamic company branding

Company identity is managed in **Settings → Company Branding** (or Django admin) and served through one centralized template include plus `GET /api/v1/branding/config/`.

- PNG, ICO and restricted declarative SVG uploads; content and extension are both validated.
- Generated favicons at 16, 32 and 48 px, a 180 px Apple Touch Icon and a multi-resolution ICO.
- Theme colour, cache-busted URLs, live preview and reset to defaults.
- No hardcoded favicon or theme-colour tags remain in upstream templates; a regression test enforces this.

See `UPSTREAM.md` for the complete list of upstream template changes.

## Quick start (development)

Detailed setup is in `docs/deployment/development-setup.md`. The short version:

```bash
cp .env.example .env
# edit .env for local development
docker compose up --build
```

Then open <http://localhost:8000/> and complete the database initialization using the configured `DB_INIT_PASSWORD`.

Backend tests:

```bash
cd backend
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
```

Mobile checks (requires Flutter 3.47+):

```bash
cd mobile/horilla_mobile
flutter pub get
dart format --output=none --set-exit-if-changed lib test tool
flutter analyze
flutter test
```

## Documentation index

- Architecture: `docs/architecture/`
- Data model: `docs/database/`
- API: `docs/api/`
- Business processes: `docs/business-process/`
- Security: `docs/security/`
- Testing: `docs/testing/`
- Deployment: `docs/deployment/`
- Development and Git workflow: `docs/development/git-workflow.md`
- Roadmap: `docs/implementation/implementation-roadmap.md`

## Licence and attribution

Derived from Horilla HR and Horilla HR Mobile, both LGPL-2.1. Preserve upstream notices and see `UPSTREAM.md` before distributing modified or compiled versions.
