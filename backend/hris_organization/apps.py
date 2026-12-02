"""HRIS Organization app configuration."""

from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class HrisOrganizationConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "hris_organization"
    verbose_name = _("Organization Structure")

    def ready(self):
        from base.checks import EXEMPT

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
