"""First-party web and API routes for company branding.

Registered by ``HrisBrandingConfig.ready()`` without editing upstream URL files.
"""

from django.urls import path

from .api_views import BrandingConfigAPIView
from .views import branding_reset, branding_settings

urlpatterns = [
    path(
        "api/v1/branding/config/",
        BrandingConfigAPIView.as_view(),
        name="hris-branding-config",
    ),
    path(
        "settings/company-branding/",
        branding_settings,
        name="hris-branding-settings",
    ),
    path(
        "settings/company-branding/<int:pk>/reset/",
        branding_reset,
        name="hris-branding-reset",
    ),
]
