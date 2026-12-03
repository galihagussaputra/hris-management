"""HRIS Organization app configuration."""

from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class HrisOrganizationConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "hris_organization"
    verbose_name = _("Organization Structure")

    def ready(self):
        from django.urls import include, path

        from base.checks import EXEMPT
        from horilla.urls import urlpatterns

        for route in (
            path("api/v1/organization/", include("hris_organization.api_urls")),
            path("", include("hris_organization.urls")),
        ):
            if route not in urlpatterns:
                urlpatterns.append(route)

        for model in (
            "SectionCompany",
            "GroupCompany",
            "JobTitleCompany",
            "JobLevelCompany",
            "GradeCompany",
        ):
            EXEMPT.setdefault(
                f"hris_organization.{model}",
                "Through table resolved through its company-scoped parent node.",
            )
