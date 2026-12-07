"""HRIS Employee app configuration."""

from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class HrisEmployeeConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "hris_employee"
    verbose_name = _("Employee Management")

    def ready(self):
        from django.urls import include, path

        from horilla.urls import urlpatterns

        routes = (
            path(
                "api/v1/employee-management/",
                include("hris_employee.api_urls"),
            ),
            path("", include("hris_employee.urls")),
        )
        for route in routes:
            if route not in urlpatterns:
                urlpatterns.append(route)

        # Importing registers the post_save identity signal and settings menu.
        # Kept inside ready() so app loading does not import models too early.
        from . import signals  # noqa: F401
        from . import sidebar  # noqa: F401
