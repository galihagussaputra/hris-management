# Initial Security Assessment — HRIS Management (Horilla 2.4.0 + Horilla Mobile master baseline)

Phase 0 evidence record, 2026-11-27. Sources: actual upstream files; no claim here is based on README text alone. This is a baseline, not a claim that the delivered system is secure.

## 1. Licensing and attribution

- Both repositories ship byte-identical **LGPL-2.1** licence texts (`LICENSE:1-2`). READMEs credit the Horilla team and contributors; no separate project copyright line appears in the licence files.
- LGPL obligations relevant to this project: keep notices and licence copies for verbatim copies (`:150-156`); mark modified files with change notices and dates (`:162-173`); provide corresponding source for distributed binaries (`:227-238`); notice and source obligations when combining/linking (`:271-310`).
- Third-party notices found: Ionicons MIT (`static/images/ionicons/LICENSE`, `static/build/vendor/ionicons/@stencil/core/LICENSE.md`) and vendored django-notifications BSD (`notifications/__init__.py:6-7`, licence file absent in tree).
- Mobile bundles Plus Jakarta Sans and JetBrains Mono font files declared in `pubspec.yaml:71-93`, but **no font licence/OFL notice file exists in the mobile repository**. This must be resolved before release; do not claim font licensing compliance.
- Action: retain `backend/LICENSE`, `mobile/horilla_mobile/LICENSE`, third-party notices and a root `NOTICE.md` describing vendored versions and modifications.

## 2. Dependency baseline

- Backend `requirements.txt` states Python 3.12/3.13/3.14 support and mostly exact pins with deliberate ceilings for compiled packages. Notable pins: Django `~=5.2.17`, DRF `==3.18.3`, SimpleJWT `==5.5.1`, PyJWT `==2.15.1`, cryptography `>=50,<51`, bleach `==6.4.0`, `django-axes[ipware]==8.3.1`, APScheduler `==3.11.3` (no Celery), `django-redis==5.4.0`, psycopg2-binary `>=2.9.13,<3`.
- Comments in `requirements.txt` cite specific CVEs cleared by the chosen versions (Django CVE-2025-64459, DRF CVE-2026-73228/73229, PyJWT PYSEC-2026 advisories, setuptools/msgpack/urllib3 issues).
- `en_core_web_sm` is installed from a direct GitHub URL with no hash; the Dockerfile asserts the installed version instead. CI uses `pip-audit` with one documented ignore (`PYSEC-2026-2860`, pdfkit, mitigated in `base.methods.generate_pdf`).
- `.trivyignore.yaml` suppresses only pip's *vendored* vulnerable manifests, with expiries (setuptools 70.3.0, msgpack 1.1.0, urllib3 2.7.0), while the actually installed versions are newer and verified in that file. Keep this distinction when running our own scans.
- Mobile: Dart SDK `^3.9.0`; CI pins Flutter 3.47.5; resolved versions include Riverpod 3.4.3, go_router 16.3.0, Dio 5.11.1, flutter_secure_storage 9.2.4, local_auth 2.3.0, geolocator 14.0.2, camera 0.11.4, ML Kit face detection 0.13.2. `dependency_overrides.path_provider_android` is a deliberate pin.
- Mobile has no dependency-audit workflow; only format/analyze/test. Add one in our CI.

## 3. Configuration and secrets

- Insecure upstream development defaults: `DEBUG=True`, `SECRET_KEY="django-insecure-default-key"`, `ALLOWED_HOSTS=["*"]` (`horilla/settings/base.py:20-26`); a fixed `DB_INIT_PASSWORD` default at `:488-494`; production validation in `horilla/settings/security.py:32-91` rejects known values and enables secure cookies/HSTS only when `SECURE_SSL_REDIRECT` is true.
- Development compose uses explicit development credentials (`dev-secret-key-change-in-production`, `horilla_pass`, etc.); production overlay requires real values via `${VAR:?}` and `env_file: .env`, publishes web `8000` only on `127.0.0.1`, and `horilla/settings/security.py` raises `ImproperlyConfigured` for unsafe production settings.
- No hardcoded production credentials or plaintext admin passwords were found in application source; demo users use PBKDF2 hashes. Test-only plaintext passwords exist in API tests.
- Our `.env.example` must contain placeholders only; production secrets must be injected, never committed. Verify with gitleaks before each release.

## 4. Web/API controls already present

- Authentication: `TenantScopedJWTAuthentication` plus `IsAuthenticated` default (`base.py:110-149`); SimpleJWT access 60 min / refresh 30 days with rotation, blacklist and password-revoke check (`:151-173`); django-axes lockout at 5 failures/30 min with trusted-proxy support (`:645-664`); session cookie 12 h, saved each request (`:689-693`).
- Authorization: `COMPANY_SCOPED_PERMISSIONS=True` by default (`:500-504`); `CompanyGroupAssignment` and `CompanyScopedBackend` scope group permissions per company; 2.3.0 fixed missing authorization checks in 36 views.
- Transport: nginx config has login rate limit 5 requests/minute burst 10 (`docker/nginx.conf:43-48`), security headers, `client_max_body_size 50M`, denies `/metrics/`, and deliberately does **not** alias `/media/` (`:70-76`). Protected media access is enforced in `base/views.py:8863-8945` (auth/JWT, ownership via `user_can_access_media`, hidden paths, no inline rendering of HTML/SVG/XML/JS, `nosniff`).
- Uploads: company icon size/extension check in `base/forms.py:745-761` (5 MB, `.jpg/.jpeg/.png/.webp/.svg` — **no MIME/dimension/SVG-content validation**); document request validator checks true final extension (`horilla_documents/models.py:140-160`); `recruitment/models.py:76-79` `validate_image()` is a no-op.
- CSRF middleware, XFrameOptions, SVGSecurityMiddleware, auditlog/AuditlogMiddleware, method-not-allowed and export-cookie middleware are enabled (`base.py:195-228`).
- CORS: `corsheaders` is installed in middleware/apps, but **no `CORS_ALLOWED_ORIGINS` / `CORS_ALLOW_ALL_ORIGINS` assignment exists in the tree** — default django-cors-headers behaviour applies. We must set explicit origins for web/mobile deployment.

## 5. Mobile controls and findings

Positive:

- JWT access/refresh stored together in `FlutterSecureStorage` under `horilla.session`, bound to the issuing host (`token_store.dart:55-99`); single-flight 401 refresh with rotation and session loss on failure (`auth_interceptor.dart:26-159`); retries only GET with `Retry-After` support (`retry_interceptor.dart:14-80`); DRF error mapping (`error_interceptor.dart:10-164`).
- Host normalisation rejects cleartext HTTP for public hosts (`host.dart:40-92`); notification deep links restricted to local paths (`notification_models.dart:52-70`); biometric is a re-entry gate at app root (`biometric_lock.dart:98-177`).

Findings to fix in our fork:

1. **iOS ATS is fully disabled** — `NSAllowsArbitraryLoads = true` in `ios/Runner/Info.plist:29-33`, wider than the app's own private-host HTTP policy. Replace with `NSExceptionDomains` for explicit local/development hosts only.
2. **Invalid Android permission name** `ACCESS_NETWORK-STATE` (hyphen) in `android/app/src/main/AndroidManifest.xml:3`; correct to `ACCESS_NETWORK_STATE`.
3. Biometric preference is stored in plain `SharedPreferences` and device passcode counts as biometric; document this accurately and decide policy (re-entry convenience, not an auth factor).
4. Session expiry is reactive (401/refresh failure), not proactive; add expiry handling consistent with SimpleJWT 60-minute access tokens.
5. No local expiry check, no certificate pinning, no mobile dependency audit, no build/release signing workflow.
6. Approval decisions are deferred until a toast window expires and are lost if the app is killed (`approvals_controller.dart:1-15,61-103`); this is a business reliability/security concern for approval integrity and must be fixed (persist pending decisions or commit immediately with compensating UI).
7. Face presence is explicitly on-device presence only, not identity matching (`face_presence_gate.dart:1-11`, `facedetection_api.dart:3-16`); backend remains authority for any attendance validation — verify in Phase 4.
8. Helpdesk/performance disabled by flags; comp-off is a static "Coming soon" card; SSO sign-in button disabled. Do not present these as delivered features.
9. iOS bundle id `com.cybrosys.horilla` and Android application id `com.cybrosys.horilla_project` differ; standardise for HRIS Management release builds and document iOS signing requirements.

## 6. Known upstream vulnerabilities and fixed versions

From the 2.4.0/2.3.x changelogs (details in `docs/architecture/initial-assessment.md`):

- 2.4.0 fixed: bank/payroll data export leakage (GHSA-m5xf-rwqv-5q3x, High), attendance validation outside manager reports (GHSA-g3xq-vrg4-4mv7), unsafe search field in shared filter (GHSA-x2mh-79q8-pqh6, High), arbitrary signed-in file access by path (GHSA-hhhg-2wq9-r83g).
- 2.3.1 fixed stored XSS in send-mail dialogs; 2.3.0 fixed a tax-formula sandbox escape, missing authorization checks in 36 views, proxy client-address handling and unbounded session rows; 2.1.8 fixed an unauthenticated RCE in the recruitment portal.
- Starting at 2.4.0 avoids these known issues. Any future upgrade must re-audit rather than assume regressions were not introduced.

## 7. Security test obligations for this project

Required test evidence (see `docs/testing/test-strategy.md`):

- Employee data isolation and cross-company scoping; salary and bank account isolation; manager access limited to own reports; document access boundaries; horizontal privilege escalation; approval authorization; export redaction; file upload authorization and SVG sanitization.
- Branding uploads specifically: malicious SVG with scripts, double extensions, MIME mismatch, oversized files, incorrect dimensions and unauthorized admin access.
- Mobile: token binding to host, refresh-rotation behaviour, session loss, cleartext rejection, deep-link sanitisation, geofence server validation, biometric gate behaviour.
- Dependency and secret scanning with gitleaks and pip-audit/Trivy in CI; no critical/high finding may remain unresolved at the production gate.

## 8. Current status

This is a baseline assessment only. Security status for the delivered system: **NOT TESTED**. All controls listed above must be re-verified after our changes and after deployment configuration is applied.
