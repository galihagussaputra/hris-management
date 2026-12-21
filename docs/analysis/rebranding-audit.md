# Repository Rebranding Audit — HRIS Management

Status: **AUDIT / PLANNING ONLY — NO RENAME IMPLEMENTED**. Prepared/updated 2026-11-30 for review. No bulk find-and-replace has been performed. No Django module, database namespace, environment variable, API contract, migration history, health response, or legal attribution has been changed. This audit is kept separate from the Phase 2 verification and Phase 3A design workstreams, and is **not** mixed with any CI security fix.

Product identity for all user-facing output is **HRIS Management**. The upstream product name is permitted only in legal attribution, provenance, compatibility identifiers, and technical/historical references.

## 1. Scope, sources, and confidence

Three read-only discovery passes completed on 2026-11-30:

| Surface | Scope | Inventory result | Confidence |
|---|---|---|---|
| Backend / web | `backend/` source, settings, templates, static assets, i18n, fixtures, migrations, docs, CI | Raw case-insensitive `horilla` line counts include `horilla` 10,094, `Horilla` 5,205, `horilla_` 5,607, `horilla.` 3,388, `HORILLA` 155; ≈1,650 files | High (direct source reads) |
| Mobile | `mobile/` Flutter app + mobile docs/CI | 300 raw tokens across **283 distinct file:line references** in 74 files: A 35, B 15, C 201, D 9, E 2, F 21 | High |
| Infra / docs / env | Everything outside `backend/` and `mobile/`, plus repository-wide `HORILLA_*` variables | 944 occurrences in 25 files outside backend/mobile; **678** are generated `horilla_api.*` callbacks in `docs/api/route-inventory.tsv` | High |

`.env` was inspected for variable **names and line numbers only**; no secret values are reproduced in this document or in any commit.

### Classification scheme

| Class | Meaning | Treatment |
|---|---|---|
| A | User-facing branding | Replace deliberately with HRIS Management; highest review care |
| B | Product documentation | Reword identity/prose; preserve technical facts |
| C | Internal technical namespace | Keep; rename only with coordinated, separately authorized plan |
| D | API / integration compatibility identifier | Keep now; any change requires a compatibility bridge and joint client release |
| E | Legal attribution / license / provenance | **Preserve verbatim**; only add dated modification notices |
| F | Historical / generated / migration / test / data reference | Preserve or regenerate from source; never bulk-edit |

---

## 2. Inventory summary by class

| Class | Backend / web | Mobile | Infra / docs / env | Representative identifiers |
|---|---:|---:|---:|---|
| A | ~45 groups across ~75 files incl. 28 `.po` catalogs | 35 line refs | 0 outside backend/mobile; 7 adjacent (Dockerfile/entrypoint) | `Horilla Dashboard` titles, launcher labels, `HorillaMark`, error-page titles, report/email defaults |
| B | ~38 groups / ~40 files | 15 line refs | 17 raw occurrences | README identity lines, doc titles, deployment prose |
| C | ~1,650 files | 201 line refs | 60 occurrences | `horilla_*` apps/classes, `HORILLA_*` env vars, storage keys, `com.cybrosys.*` paths |
| D | 6 backend groups + 4 consumers | 9 line refs | 10 occurrences | `product:"horilla"`, `/api/v1`, `X-Horilla-Pivot-*`, bundle IDs, `horilla.session` |
| E | ~12 groups | 2 line refs | 30 occurrences | `LICENSE`, `NOTICE.md`, `UPSTREAM.md`, Docker Hub notices |
| F | ~14 groups | 21 line refs | 827 occurrences (678 generated) | migration codenames, `perm_baseline.json`, `route-inventory.tsv`, test fixtures |

---

## 3. User-facing branding occurrences (Class A) — listed separately from internal identifiers

### 3.1 Backend / web

| File / component | Current reference | Proposed action | Risk |
|---|---|---|---|
| `backend/static/auth/login.html:7`, `forgot-password.html:7`, `reset.html:7` | `<title>Login - Horilla Dashboard</title>` / `Reset Password - Horilla Dashboard` | Replace literal titles with HRIS Management or dynamic branding include | High — unauthenticated visibility |
| `backend/templates/403.html:114`, `404.html:229`, `405.html:114` | `<title>{% trans "Horilla" %}</title>` | Reword translatable string | Medium |
| `backend/templates/login.html:9,45,130-135` | Dynamic title (good); placeholder `adam.luis@horilla.com`; logo alt `Horilla` | Keep dynamic title; replace placeholder and alt text | Medium |
| `backend/templates/initialize_database/horilla_company.html:3`, `horilla_user.html:36,64,110`, `horilla_user_signup.html:3,31,72,113` | `Horilla HRMS`, “initialize the Horilla HRMS database”, signup copy, alt/email placeholders | Reword strings; **do not rename template paths** | Medium |
| `backend/horilla_theme/templates/login.html:131`, `forgot_password.html:106`, `reset_password.html`, `initialize_database/horilla_user_signup.html:72,113` | Theme overrides with same placeholders | Apply consistently; theme loader takes precedence (`base.py:319-323`) | Medium |
| `backend/recruitment/templates/candidate/success.html:63,68`, `survey/candidate_survey_form.html:96,101`, `self_login.html:123`; theme copies | `{{ hq_company.company|default:"Horilla" }} Careers`, default initials, placeholder email | Replace defaults; keep company-driven path | High — public candidate pages |
| `backend/base/templates/base/settings/system_preferences.html:92,99` and theme override | `Horilla HR` + `horilla_version`, upstream release-notes URL | Rebrand label; point release notes at internal changelog while retaining attribution | Medium |
| `backend/base/templates/base/setup_checklist_banner.html:190` | `Get started with Horilla HR` | Reword | Low |
| `backend/static/build/js/dashboardDriver.js:7,29,45` | `Horilla dashboard section`, `Horilla Dashboard Tiles`, `Horilla Hr Apps...` | Edit JS + `djangojs.po` catalogs | Medium |
| `backend/base/forms.py:3296-3308` | Password-reset email `name = "Horilla"`, logo `images/ui/horilla-sticker-round.png` | Source from `hris_branding.build_view()` | Medium |
| `backend/base/dashboard.py:224`, `sidebar.py:780`, `master_import/datasets/base.py:66`, `whatsapp/models.py:29` | Help/hint strings naming Horilla | Reword via gettext | Low |
| `backend/report/async_export.py:101,156`; `report/delivery.py:209,252,259`; `report/export.py:431,490,1129,1131,1400`; `report/views/standard_reports.py:64` | Email subjects, XLSX footers, document titles, `product_name="Horilla HR · Standard Reports"` | Route through branding product name; update matching test expectation `report/tests/test_standard_reports.py:389` | Medium |
| `backend/payroll/templates/payroll/mail_templates/default.html:80` (active), onboarding templates (commented) | `images/ui/horilla-logo.png` | First-party logo URL | Medium |
| `backend/load_data/mail_log_data.json:6-1332`; `load_data/mail_templates.json:271` | `Welcome to Horilla...`, `The Horilla HR Team`, automated message | Regenerate demo fixtures only if customer-visible; never hand-edit bulk JSON | Low |
| `backend/horilla/locale/*/LC_MESSAGES/django.po` (28 catalogs) and `djangojs.po` | `msgid "Horilla"`, `"Horilla HR"`, `"Horilla HRMS"`, report subjects | After source edits: `makemessages` / `compilemessages` for all locales; `.mo` files are binary | Medium |
| `backend/horilla_api/urls.py:10-18` | Swagger title `Horilla API`, description, `terms_of_service`, `support@horilla.com`, `license="BSD License"` | Edit `openapi.Info(...)` metadata in place; keep `default_version="v1"`; correct licence string to LGPL-2.1 | Medium |
| `backend/Dockerfile:132-140` | OCI title `Horilla HR`, vendor `Horilla`, URL/doc URLs, source URL, licence | Change title/vendor/url/docs to HRIS Management; **retain `image.source` or add provenance label** | Medium–High (legal) |
| `backend/docker/entrypoint.sh:4` | `Starting Horilla HR...` | `Starting HRIS Management...` | Low |

### 3.2 Mobile

| File / component | Current reference | Proposed action | Risk |
|---|---|---|---|
| `mobile/horilla_mobile/android/app/src/main/res/values/strings.xml:5`; debug `:6` | `Horilla`, `Horilla dev` launcher labels | Replace labels; keep debug distinct | High / Medium |
| `mobile/horilla_mobile/ios/Runner/Info.plist:10,18,37` | Display name, bundle name, Face-ID reason `Horilla HR` | Replace with product name | High / Medium |
| `mobile/horilla_mobile/pubspec.yaml:2` | Description `Horilla HR — ...` | Replace | Low |
| `mobile/horilla_mobile/web/manifest.json:2-3`, `web/index.html:26,32` | `horilla_mobile` PWA name/title | Replace | Medium |
| `mobile/horilla_mobile/lib/l10n/app_en.arb:3,8` | `appTitle = Horilla HR`; sign-in subcopy | Replace | High |
| `mobile/horilla_mobile/lib/shared/widgets/horilla_mark.dart:18,23,35,40,46,74` | `Assets/horilla-logo.png`, semantics `Horilla`, wordmark | Point to first-party artwork via single widget | High |
| `mobile/horilla_mobile/lib/app.dart:100`, `core/auth/biometric_lock.dart:169,200`, `features/auth/ui/sign_in_screen.dart:166`, `features/home/ui/home_screen.dart:212` | `HorillaMark*` usages, unlock reason | Update through shared widget and copy | Medium–High |
| `mobile/horilla_mobile/lib/features/employee/ui/me_screen.dart:165,178`, `not_in_this_build_screen.dart:41`, `approvals_screen.dart:246`, `announcements_screen.dart:376`, `face_presence_gate.dart:238`, `face_enrolment_screen.dart:240`, `core/auth/session.dart:92`, `core/api/api_failure.dart:107`, `lib/features/auth/data/auth_api.dart:65,78,80,81` | User-visible error/help/footer copy naming Horilla | Reword copy; keep contract semantics in `auth_api.dart:62` intact | Medium |
| `Assets/horilla-logo.png`, `Assets/horilla-app-icon.png`, Android mipmaps (5), iOS `AppIcon.appiconset/*.png` (39), web icons (5) | Upstream artwork | Supply first-party artwork; visual review required (PNGs contain no embedded text) | High |

Several A strings are test-asserted: `test/features/approvals/approvals_screen_test.dart:128`, `test/features/sign_in_screen_test.dart:47`. A and D strings coexist in `auth_api.dart`, `api_failure.dart`, and `sign_in_screen.dart`; bulk replacement is prohibited.

### 3.3 Product documentation (Class B, user-facing identity only)

- `README.md:3,12,13` (attribution at `:83` is Class E and preserved).
- `docs/api/current-api-inventory.md:1`; `docs/api/mobile-api-mapping.md:3`; `docs/database/current-data-model.md:1`; `docs/deployment/production-deployment.md:23,58`; `docs/security/initial-security-assessment.md:1`; `docs/implementation/implementation-roadmap.md:8,59-61`; `docs/architecture/initial-assessment.md:1`; `mobile/README.md:3,12,16,66,78-79,84,102,111,125,128,143`; `mobile/horilla_mobile/README.md:1`.
- `mobile/README.md:7` CI badge and `:145` security-advisory URL need repointing; preserve API facts and provenance.

---

## 4. Internal technical identifiers (Class C) — keep by default

| Group | Exact evidence | Why it is not a branding target |
|---|---|---|
| Django apps/packages | `backend/horilla/settings/base.py:46-98` (`horilla`, `horilla_api`, `horilla_audit`, `horilla_auth`, `horilla_theme`, `horilla_tour`, `horilla_widgets`, …); `horilla/settings`, `horilla.urls`, `horilla.wsgi` | Migration/app-label/import identity; upstream merge compatibility |
| Framework classes | `HorillaModel`, `HorillaUser`, `HorillaCompanyManager`, `HorillaListView`, `HorillaFilterSet`, `HorillaMultiSelectField`, `horilla-widget/` prefix `horilla/urls.py:157`, generic template paths | API used across ~1,650 backend files |
| Mobile internals | Dart package `horilla_mobile` (`pubspec.yaml:1`, test/tool imports), `HorillaApp` class, widget file names, `mobile/.gitignore:42-50`, workflow `working-directory` | Internal only; rename requires coordinated import/path changes, no branding benefit |
| Environment variables | `HORILLA_ENV`, `HORILLA_SKIP_RELEASE_TASKS`, `HORILLA_TRUSTED_PROXIES`, `HORILLA_FIRST_DAY_OF_WEEK`, `HORILLA_REQUIRE_SCHEDULER`, `HORILLA_SCHEDULER_HISTORY_DAYS`, `HORILLA_ALLOW_PYTHON_TAX_FORMULAS`, settings dicts `HORILLA_DATE_FORMATS`/`HORILLA_TIME_FORMATS`, `HORILLA_DBTEMPLATE_*` | Operational contract; see §6 bridge plan |
| Mobile storage/interceptor keys | `horilla.session` (`token_store.dart:59`), `horilla.profile` (`profile_store.dart:74`), `horilla.biometric_unlock` (`biometric_lock.dart:26`), `horilla.skipAuth`/`horilla.retried` (`auth_interceptor.dart:157-158`), `horilla.retryAttempt` (`retry_interceptor.dart:22`) | Changing silently logs users out or loses preferences |
| Process/nginx/internal names | `gunicorn.conf.py:1,38` `proc_name="horilla-hrms"`, `backend/docker/nginx.conf:43,47` `horilla_login*`; public `infrastructure/nginx/nginx.conf` already uses `hris_login` | Internal only |
| Vendored upstream CI/docs | `backend/.github/**`, `mobile/.github/workflows/ci.yml`, `backend/docker/dockerhub/README.md` | Inert provenance records, not active monorepo workflows |
| Generated inventory | `docs/api/route-inventory.tsv:2-697` (678 `horilla_api.api_views.*` callbacks) | Regenerate from code; never hand-edit |

Composite project/service names are already first-party neutral: `docker-compose.yml:1` `name: hris-management`, services `web`/`scheduler`/`db`/`redis`/`nginx`, `scripts/backup_restore_drill.sh:15,24` default `hris-management`, `hris_management` DB, `hris_restore_drill` scratch DB.

---

## 5. API / integration compatibility identifiers (Class D) — compatibility bridge required

| Identifier | Exact evidence | Consumer | Compatibility impact |
|---|---|---|---|
| `/health/` `product: "horilla"`, `api: 1` | `backend/horilla/urls.py:38-57,163`; `backend/horilla/__version__.py:1,16`; `backend/horilla_api/tests/test_health_version.py:26`; `docs/testing/test-results.md:27` | `mobile/.../auth_api.dart:53,62` (`product == 'horilla'`), `auth_models.dart:21`; `server_compatibility_test.dart:24,35,47,60` | Changing the value breaks sign-in unless both Dart checks and fixtures are updated in the same release |
| API paths and misspellings | `api_client.dart:16,54`; `auth_api.dart:36,53,128`; `auth_interceptor.dart:129`; `facedetection_api.dart:35` (`/api/facedetection/setup/`); `docs/api/mobile-api-mapping.md:40,61,76` (`reimbusement`) | Mobile client | Route renames break installed clients |
| Response headers | `report/pivot_limits.py:31-32` `X-Horilla-Pivot-Truncated`, `X-Horilla-Pivot-Limit`; tests `test_report_execution.py:675-682` | API consumers | Header renames require client coordination |
| Mobile bundle IDs | `android/app/build.gradle.kts:11,27` `com.cybrosys.horilla_project`; `MainActivity.kt:1`; iOS `Runner.xcodeproj/project.pbxproj:508,691,714` `com.cybrosys.horilla` (with `DEVELOPMENT_TEAM` at `:501,684,707`) | Play Store / App Store, signing, installed upgrades | Renaming creates a new app listing and invalidates provisioning/signing history |
| Upstream demo hosts | `sign_in_screen.dart:19` `hr.demo.horilla.com`; `main_preview.dart:479`; `tool/demo_screenshots.dart:4,131`; tests `sign_in_screen_test.dart:47`, request fixtures | UX/tooling | Replace only with a deliberate product/company host decision |
| OpenAPI `default_version="v1"` | `horilla_api/urls.py:11-18` | API clients | Keep unchanged |

**Health decision:** the `/health/` product identifier stays `"horilla"` during this audit. A transition, if ever approved, must first make the mobile client accept both the legacy and new value, ship that client, then switch the backend, then remove the legacy acceptance in a later release.

---

## 6. Legal / provenance (Class E) — preserve verbatim

Must remain unchanged:

- `LICENSE` (root and `backend/LICENSE`, LGPL-2.1), all copyright lines.
- `NOTICE.md:9-10,12,24-30`; `UPSTREAM.md:1-61` including upstream URLs, versions (`backend 2.4.0` / `6c15617b8297b7a6775daa6c29aefcc48b1eb29f`, mobile `ae33dbf70668d2176b3689ea5a0f70f4d062ba96`), modification log, and dated notices.
- `README.md:81-83` attribution; `backend/README.md`, `CHANGELOG.md`, `SECURITY.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md:63`; `mobile/README.md:153,155`; `mobile/LICENSE`.
- `backend/docker/dockerhub/notice-canonical.md`, `notice-legacy.md`, `render.sh:4-12`; third-party notices under `backend/static/images/ionicons/`, `backend/static/build/vendor/ionicons/@stencil/core/`, `backend/notifications/__init__.py`.
- Upstream governance metadata `backend/.github/CODEOWNERS:1,21-57`, issue templates, publish workflows.

Permitted with review:

- Add new dated entries to `UPSTREAM.md` / `NOTICE.md` when a first-party change is made; never rewrite existing entries.
- Correct the OpenAPI licence string from `BSD License` to `LGPL-2.1` in `horilla_api/urls.py:17` as an accuracy fix, not a licence change.
- Update OCI `image.title`/`vendor`/`url`/`documentation` while retaining `image.source` and `image.licenses` (`backend/Dockerfile:132-140`).

Open licensing item already recorded: `UPSTREAM.md:29` and `NOTICE.md:24-26` flag bundled Plus Jakarta Sans / JetBrains Mono fonts; resolve before distributing compiled mobile artifacts. This is not part of rebranding implementation.

---

## 7. Explicit rename decisions

### 7.1 Identifiers that may be changed (A/B, controlled)

- A-class strings listed in §3.1 and §3.2, including static auth page titles, error-page titles, placeholders/alt text, candidate pages, tour/help/email/export strings, `.po` msgids, Swagger `Info` metadata, OCI display labels (with provenance retained), entrypoint banner, and mobile launcher/PWA/app copy + artwork.
- B-class product identity prose listed in §3.3.
- Nothing in this list is changed by this audit; each item requires its own reviewed implementation commit.

### 7.2 Identifiers needing a compatibility bridge (C/D)

1. `HORILLA_ENV` → `HRIS_ENV`; `HORILLA_SKIP_RELEASE_TASKS` → `HRIS_SKIP_RELEASE_TASKS`; `HORILLA_TRUSTED_PROXIES` → `HRIS_TRUSTED_PROXIES`; deferred `HORILLA_FIRST_DAY_OF_WEEK`, `HORILLA_REQUIRE_SCHEDULER`, `HORILLA_SCHEDULER_HISTORY_DAYS`, `HORILLA_ALLOW_PYTHON_TAX_FORMULAS`.
2. `/health/` `product:"horilla"` → new value (mobile accept-both first).
3. Mobile bundle IDs / `applicationId` (store and signing decision first).
4. Mobile storage keys and Dart package name (migration path first).
5. API paths, pivot headers, `reimbusement` spelling, `default_version="v1"` (keep unless joint client release).

Bridge plan for environment variables (phase N → N+2):

| Release | Action |
|---|---|
| N (now, not implemented) | Add aliases/adapter; new name wins, legacy consulted only when new is unset; emit one deprecation warning naming the variable only (never its value); keep legacy names in `.env.example` commented as deprecated |
| N+1 (≤30 days) | Flip root Compose (`docker-compose.yml`, `docker-compose.prod.yml`), CI (`.github/workflows/backend.yml:30`), `.env.example`, docs, and entrypoint to `HRIS_*`; aliases still active |
| N+2 (≤60–90 days) | Remove legacy reads/exports; keep only a dated note in `UPSTREAM.md`; re-run Phase 0 audit on upstream upgrade |

Container path: map old → new in Compose, e.g. `HORILLA_ENV: ${HRIS_ENV:-${HORILLA_ENV:-development}}`; entrypoint `skip="${HRIS_SKIP_RELEASE_TASKS:-${HORILLA_SKIP_RELEASE_TASKS:-0}}"`. Settings path: `env("HRIS_ENV", default=env("HORILLA_ENV", default=""))`. Preserve the web `0` / scheduler `1` release-task split in both Compose files through N+1; verify with `backend/base/tests/test_scheduling.py:193`.

### 7.3 Identifiers that must not be changed

- All Class E legal/provenance files and lines in §6.
- All Class C internal namespaces in §4 (Django apps/packages, module paths, framework classes, migration files, DB index names, model/codenames).
- Migration and DB identity: `horilla_auth/migrations/0001_initial.py:69-74` (`HorillaUser`, `db_table="auth_user"`); `base/migrations/0001_initial.py:1139` (`HorillaMailTemplate`), `0002_initial.py:794-817`, `0017_...:113` (codenames); `horilla_automations/migrations/0001_initial.py:102,122` and `0003_...:23,33` (FKs); `horilla_meet/migrations/0001_initial.py:254,260` (index names); `horilla_tour/migrations/0002…0088` (87 files); `perm_baseline.json`; `AUTH_USER_MODEL`, `ROOT_URLCONF`, `WSGI_APPLICATION`.
- Class F generated/historical references: `docs/api/route-inventory.tsv`, `docs/testing/test-results.md:25-27`, `docs/analysis/phase-2-final-verification.md` contract lines, demo emails/company names in `load_data/*.json`.
- `/health/` `product:"horilla"` until the §5 bridge is executed.
- `.env` values/secrets; only names/line numbers were inspected.

---

## 8. Per-proposal migration risk, compatibility, rollback, and regression tests

| ID | Proposed rename (exact identifiers) | Migration risk | Compatibility impact | Rollback strategy | Required regression tests |
|---|---|---|---|---|---|
| P-1 | A-class backend template/static/email/export strings and 28 `.po` catalogs (§3.1) | Low–Medium: translatable strings and compiled `.mo` need regeneration; no data migration | No API/schema change; screenshots and user copy change | Revert the single commit and recompile catalogs; no data rollback | `python manage.py test hris_branding` (19 tests), `base.tests.test_protected_media_hidden_paths`, `report.tests.test_standard_reports`, template render tests, `makemessages`/`compilemessages` diff check, manual login/error/candidate page verification (NOT TESTED locally) |
| P-2 | `horilla_api/urls.py:10-18` OpenAPI Info metadata; licence string to LGPL-2.1 | Low: single file; keep `default_version="v1"` | Swagger/ReDoc visible; schema path list unchanged | Revert the file | `python manage.py test horilla_api` (150 tests), `test_api_versioning.py:14-45`, schema path assertion |
| P-3 | `backend/Dockerfile:132-140` OCI labels + `backend/docker/entrypoint.sh:4` banner | Medium: provenance labels must retain upstream `image.source`/licence | Registry metadata only; no runtime behavior | Revert labels and rebuild image | Image label inspection, `docker-compose config -q` dev/prod, entrypoint smoke test via fresh container |
| P-4 | B-class docs identity lines (§3.3) | Low | None | Revert doc commit | Link/badge check, `git diff --check`, no code tests required |
| P-5 | Mobile A-class labels/copy/assets (§3.2) | High for artwork/launcher labels; medium for copy; store review may be needed | Installed app display changes; no API/schema change | Revert commit and rebuild; store metadata rollback if already published | `flutter pub get`, `dart format`, `flutter analyze`, `flutter test` (incl. `approvals_screen_test.dart:128`, `sign_in_screen_test.dart:47`), Android/iOS build, screenshot review — all **NOT TESTED** locally until Flutter SDK is available |
| P-6 | `HORILLA_*` → `HRIS_*` env vars (§7.2) | High: controls migrations (`HORILLA_SKIP_RELEASE_TASKS`) and production security gate (`HORILLA_ENV`); aliases required through N+2 | Deployment configs and CI must move together; web-only release tasks must stay | Restore prior Compose/entrypoint/settings commit; aliases make rollback to legacy names safe | `base/tests/test_scheduling.py:193`, `docker-compose config -q` dev/prod, clean-DB startup with 329 migrations, `/health/` + `/ready/`, local `manage.py check`, CI workflow green run |
| P-7 | `/health/` `product:"horilla"` → new value | High: mobile sign-in gate | Requires joint mobile release; docs/test fixtures pin the literal | Revert backend value while mobile still accepts both | Live mobile ↔ backend contract suite, `test_health_version.py:26`, `server_compatibility_test.dart:24,35,47,60`, docs updates — Phase 4 gate |
| P-8 | Android `applicationId`/namespace and iOS bundle ID | Very high: new store listing, signing/provisioning invalidation, upgrade path lost | Existing installs cannot upgrade in place | Store/signing decision required before any change; roll back both platform configs and re-sign with original profile | Play Console/App Store audit, version-code floor check (`pubspec.yaml:5-11`, `build.gradle.kts:32-37`), install/upgrade smoke test — **NOT TESTED** |
| P-9 | Mobile storage keys `horilla.session` etc. + Dart package `horilla_mobile` | Medium–High: key change logs users out; package rename touches many imports, no store effect | Existing sessions/preferences lost without a key migration | Keep keys; if changed, add read-both/write-new migration and revert path changes | Token/profile/biometric/interceptor tests, package-import build. Currently **no change proposed**. |
| P-10 | Internal namespaces, migrations, codenames, DB tables/indexes | Very high: migration identity, permissions, upstream merge conflict | Breaks all historical evidence and installed databases | Not proposed; do not revert because never change | `makemigrations --check --dry-run`, full migration apply on scratch DB, permission baseline comparison |
| P-11 | Legal/provenance files (§6) | Legal high | Licence/compliance impact | Not proposed; preserve verbatim | Legal review; `git diff` must show no changes to these files |

---

## 9. Migration plan (sequencing, if authorized later)

1. Do **nothing** in this audit. Keep all current contracts.
2. First authorized slice: A/B prose and metadata that does not affect code paths (P-1, P-2, P-4, P-3 with provenance retained). Verify with targeted tests and fresh docs.
3. Second slice: environment-variable aliases (P-6 phase N), with no behavior change and deprecation warnings only. Verify web-only migrations and CI.
4. Third slice: flip env names (N+1) and mobile A-class copy/assets (P-5) with full Flutter verification.
5. Fourth slice, only after a shipped accepting mobile client: health identifier bridge (P-7).
6. Store/bundle-ID changes (P-8) and storage-key changes (P-9) require separate product and migration decisions; they are not part of this roadmap.
7. Never touch P-10/P-11. On every upstream upgrade, re-run the Phase 0 provenance audit and reconcile `UPSTREAM.md` with new dated entries.

## 10. Audit verdict

- Repository product identity is already HRIS Management at the first-party layer (`README.md`, `local_settings.py:51`, `hris_branding`, Compose project name), but upstream branding remains widely visible in Class A surfaces (backend templates/emails/exports/Swagger, mobile labels/copy/assets, OCI labels).
- The highest-risk compatibility wires are the `/health/` product probe, mobile bundle IDs, storage keys, and `HORILLA_SKIP_RELEASE_TASKS`.
- Legal/provenance files are intact and must stay intact; the font-notice gap is a separate licensing action.
- No rename has been implemented. This audit is ready for review only.

## 11. Authorization boundary

This document and the two other analysis documents are the only artifacts of this workstream. No Phase 3A implementation, no rebranding implementation, no CI/security fix, no API contract change, no database/schema/migration change, no Django package rename, no environment-variable change, and no legal/provenance edit is authorized here. Explicit approval is required before any implementation begins.
