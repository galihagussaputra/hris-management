"""
First-party HRIS Management settings.

This module is committed and loaded by default so clean checkouts (CI, fresh
deployments) get the HRIS branding app and required template/context hooks.
Deployment-specific overrides belong in ``local_settings.py`` (gitignored).
"""

import os

from django.utils.translation import gettext_lazy as _

from .base import BASE_DIR, INSTALLED_APPS, LANGUAGES, LOCALE_PATHS, TEMPLATES

# First-party apps are appended after upstream apps so upstream app labels,
# migrations and discovery order are preserved.
_HRIS_BRANDING_APP = "hris_branding.apps.HrisBrandingConfig"
_HRIS_ORGANIZATION_APP = "hris_organization.apps.HrisOrganizationConfig"
_HRIS_EMPLOYEE_APP = "hris_employee.apps.HrisEmployeeConfig"
_HRIS_MOVEMENT_APP = "hris_movement.apps.HrisMovementConfig"
for _app in (_HRIS_BRANDING_APP, _HRIS_ORGANIZATION_APP, _HRIS_EMPLOYEE_APP, _HRIS_MOVEMENT_APP):
    if _app not in INSTALLED_APPS:
        INSTALLED_APPS.append(_app)

# HRIS Management (2026-11-30): one context processor supplies the single
# branding payload to every template. Upstream favicon markup is removed by
# scripts/normalize_branding_templates.py and replaced with one shared include.
_TEMPLATE_OPTIONS = TEMPLATES[0]["OPTIONS"]
_HRIS_CONTEXT = "hris_branding.context_processors.branding"
if _HRIS_CONTEXT not in _TEMPLATE_OPTIONS["context_processors"]:
    _TEMPLATE_OPTIONS["context_processors"].append(_HRIS_CONTEXT)

# Dynamic company identity is enabled for this deployment. The first-party
# context processor keeps the legacy title variable consistent with the
# branding profile rather than relying on duplicated upstream template logic.
WHITE_LABELLING = True

# Indonesian is not in Horilla's upstream LANGUAGES list, so add it rather
# than replacing the existing catalog.
if not any(code == "id" for code, _label in LANGUAGES):
    LANGUAGES = list(LANGUAGES) + [("id", _("Indonesian"))]

# Our gettext catalogs live beside the first-party apps; upstream catalogs
# remain in backend/horilla/locale.
_hris_locale = os.path.join(BASE_DIR, "locale")
if _hris_locale not in LOCALE_PATHS:
    LOCALE_PATHS = list(LOCALE_PATHS) + [_hris_locale]

# Branding fallbacks used before a company profile exists.
HRIS_BRANDING_DEFAULT_NAME = os.environ.get(
    "HRIS_BRANDING_DEFAULT_NAME", "HRIS Management"
)
HRIS_BRANDING_DEFAULT_COLOR = os.environ.get("HRIS_BRANDING_DEFAULT_COLOR", "#0d6efd")

# Horilla installs corsheaders but ships no origin configuration. JWT bearer
# requests do not need credentials, so keep CORS_ALLOW_CREDENTIALS false.
CORS_ALLOWED_ORIGINS = [
    origin
    for origin in os.environ.get(
        "CORS_ALLOWED_ORIGINS", "http://localhost:8000"
    ).split(",")
    if origin
]
CORS_ALLOW_CREDENTIALS = False
