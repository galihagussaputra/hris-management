"""
HRIS Management branding app.

First-party extension. Upstream Horilla branding lives partly in ``base``
(``Company.icon``) and partly in ``horilla_theme`` (color themes). This app is
the home for the company-specific branding profile, safe asset pipeline and
centralized template/API configuration. It is intentionally separate from the
vendored upstream apps so upgrades remain tractable.
"""

from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class HrisBrandingConfig(AppConfig):
    """Django app configuration for HRIS Management branding."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "hris_branding"
    verbose_name = _("Company Branding")

    def ready(self):
        """Register first-party routes without editing upstream URL files."""

        from django.urls import include, path

        from horilla.urls import urlpatterns

        route = path("", include("hris_branding.urls"))
        if route not in urlpatterns:
            urlpatterns.append(route)

        # HRIS Management (2026-11-30): BrandingProfile is a settings singleton
        # resolved by explicit company lookup (or its null-company default).
        # Register the reviewed exception at runtime instead of editing the
        # upstream tenancy check file.
        from base.checks import EXEMPT

        EXEMPT.setdefault(
            "hris_branding.BrandingProfile",
            "Branding settings singleton resolved by explicit company lookup.",
        )

    # HRIS Management (2026-11-30): first-party app; no upstream code modified.
