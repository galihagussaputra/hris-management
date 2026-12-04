"""First-party organization structure models.

Phase 3A Feature 1: Section and Group foundation. Upstream models/migrations are
not modified. Company scope uses explicit through tables for DB-enforced
(node, company) uniqueness while exposing a HorillaCompanyManager-compatible
`company_id` M2M.
"""

from __future__ import annotations

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.urls import reverse, reverse_lazy
from django.utils.translation import gettext_lazy as _

from base.horilla_company_manager import HorillaCompanyManager
from base.models import Company, Department
from horilla.models import HorillaModel
from horilla_audit.models import HorillaAuditLog
from horilla_views.cbv_methods import render_template


class OrganizationScopedModel(HorillaModel):
    """Abstract base for company-scoped organization nodes."""

    name = models.CharField(max_length=150, verbose_name=_("Name"))
    code = models.CharField(max_length=50, blank=True, default="", verbose_name=_("Code"))
    description = models.TextField(blank=True, default="", verbose_name=_("Description"))
    effective_from = models.DateField(null=True, blank=True, verbose_name=_("Effective From"))
    effective_to = models.DateField(null=True, blank=True, verbose_name=_("Effective To"))

    objects = HorillaCompanyManager()

    class Meta:
        abstract = True

    def clean_fields(self, exclude=None):
        if self.code is None:
            self.code = ""
        super().clean_fields(exclude=exclude)

    def clean(self):
        super().clean()
        if not self.name or not self.name.strip():
            raise ValidationError({"name": _("Name is required.")})
        self.name = self.name.strip()
        if self.effective_from and self.effective_to and self.effective_to < self.effective_from:
            raise ValidationError({"effective_to": _("Effective to must be on or after effective from.")})
        if self.code is None:
            self.code = ""
        self.code = self.code.strip()

    def company_names(self):
        return ", ".join(self.company_id.values_list("company", flat=True))

    def status(self):
        return _("Active") if self.is_active else _("Archived")


class Section(OrganizationScopedModel):
    """Functional section under an upstream Department."""

    department_id = models.ForeignKey(
        Department,
        on_delete=models.PROTECT,
        related_name="hris_sections",
        verbose_name=_("Department"),
    )
    company_id = models.ManyToManyField(
        Company,
        through="SectionCompany",
        through_fields=("section", "company"),
        related_name="hris_sections",
        blank=True,
        verbose_name=_("Company"),
    )
    history = HorillaAuditLog(
        related_name="history_set",
        bases=[HorillaModel],
    )

    class Meta:
        verbose_name = _("Section")
        verbose_name_plural = _("Sections")
        constraints = [
            models.UniqueConstraint(
                fields=["department_id", "name"],
                name="hris_org_section_dept_name_unique",
            ),
            models.UniqueConstraint(
                fields=["department_id", "code"],
                condition=~Q(code=""),
                name="hris_org_section_dept_code_unique",
            ),
        ]

    def __str__(self):
        return str(self.name)

    def get_update_url(self):
        return reverse_lazy("organization-section-update", kwargs={"pk": self.pk})

    def get_archive_url(self):
        return reverse_lazy("organization-section-archive", kwargs={"pk": self.pk})

    def get_delete_instance(self):
        return self.pk

    def detail_view(self):
        return reverse("organization-section-detail", kwargs={"pk": self.pk})

    def actions(self):
        return render_template(
            path="hris_organization/section_actions.html",
            context={"instance": self},
        )

    def detail_view_actions(self):
        return render_template(
            path="hris_organization/section_detail_actions.html",
            context={"instance": self},
        )


class SectionCompany(models.Model):
    """Explicit company scope row for a Section."""

    section = models.ForeignKey(
        Section, on_delete=models.CASCADE, related_name="section_companies"
    )
    company = models.ForeignKey(
        Company, on_delete=models.CASCADE, related_name="section_company_scopes"
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["section", "company"],
                name="hris_org_section_company_unique",
            )
        ]

    def __str__(self):
        return f"{self.section} - {self.company}"


class Group(OrganizationScopedModel):
    """Functional group under a Section. Not Django auth.Group."""

    section_id = models.ForeignKey(
        Section,
        on_delete=models.PROTECT,
        related_name="groups",
        verbose_name=_("Section"),
    )
    company_id = models.ManyToManyField(
        Company,
        through="GroupCompany",
        through_fields=("group", "company"),
        related_name="hris_org_groups",
        blank=True,
        verbose_name=_("Company"),
    )
    history = HorillaAuditLog(
        related_name="history_set",
        bases=[HorillaModel],
    )

    class Meta:
        verbose_name = _("Group")
        verbose_name_plural = _("Groups")
        constraints = [
            models.UniqueConstraint(
                fields=["section_id", "name"],
                name="hris_org_group_section_name_unique",
            ),
            models.UniqueConstraint(
                fields=["section_id", "code"],
                condition=~Q(code=""),
                name="hris_org_group_section_code_unique",
            ),
        ]

    def __str__(self):
        return str(self.name)

    def section_department(self):
        """Department inherited through the parent Section, for list/detail columns."""
        return self.section_id.department_id

    def get_update_url(self):
        return reverse_lazy("organization-group-update", kwargs={"pk": self.pk})

    def get_archive_url(self):
        return reverse_lazy("organization-group-archive", kwargs={"pk": self.pk})

    def get_delete_instance(self):
        return self.pk

    def detail_view(self):
        return reverse("organization-group-detail", kwargs={"pk": self.pk})

    def actions(self):
        return render_template(
            path="hris_organization/group_actions.html",
            context={"instance": self},
        )

    def detail_view_actions(self):
        return render_template(
            path="hris_organization/group_detail_actions.html",
            context={"instance": self},
        )


class GroupCompany(models.Model):
    """Explicit company scope row for a Group."""

    group = models.ForeignKey(
        Group, on_delete=models.CASCADE, related_name="group_companies"
    )
    company = models.ForeignKey(
        Company, on_delete=models.CASCADE, related_name="group_company_scopes"
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["group", "company"],
                name="hris_org_group_company_unique",
            )
        ]

    def __str__(self):
        return f"{self.group} - {self.company}"


class JobTitle(OrganizationScopedModel):
    """Functional job title under a Group."""

    group_id = models.ForeignKey(
        Group,
        on_delete=models.PROTECT,
        related_name="job_titles",
        verbose_name=_("Group"),
    )
    company_id = models.ManyToManyField(
        Company,
        through="JobTitleCompany",
        through_fields=("job_title", "company"),
        related_name="hris_job_titles",
        blank=True,
        verbose_name=_("Company"),
    )
    history = HorillaAuditLog(
        related_name="history_set",
        bases=[HorillaModel],
    )

    class Meta:
        verbose_name = _("Job Title")
        verbose_name_plural = _("Job Titles")
        constraints = [
            models.UniqueConstraint(
                fields=["group_id", "name"],
                name="hris_org_jobtitle_group_name_unique",
            ),
            models.UniqueConstraint(
                fields=["group_id", "code"],
                condition=~Q(code=""),
                name="hris_org_jobtitle_group_code_unique",
            ),
        ]

    def __str__(self):
        return str(self.name)

    def group_section(self):
        """Section inherited through the parent Group, for list/detail columns."""
        return self.group_id.section_id

    def group_department(self):
        """Department inherited through Group -> Section, for list/detail columns."""
        return self.group_id.section_id.department_id

    def get_update_url(self):
        return reverse_lazy("organization-job-title-update", kwargs={"pk": self.pk})

    def get_archive_url(self):
        return reverse_lazy("organization-job-title-archive", kwargs={"pk": self.pk})

    def get_delete_instance(self):
        return self.pk

    def detail_view(self):
        return reverse("organization-job-title-detail", kwargs={"pk": self.pk})

    def actions(self):
        return render_template(
            path="hris_organization/job_title_actions.html",
            context={"instance": self},
        )

    def detail_view_actions(self):
        return render_template(
            path="hris_organization/job_title_detail_actions.html",
            context={"instance": self},
        )


class JobTitleCompany(models.Model):
    """Explicit company scope row for a JobTitle."""

    job_title = models.ForeignKey(
        JobTitle, on_delete=models.CASCADE, related_name="job_title_companies"
    )
    company = models.ForeignKey(
        Company, on_delete=models.CASCADE, related_name="job_title_company_scopes"
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["job_title", "company"],
                name="hris_org_jobtitle_company_unique",
            )
        ]

    def __str__(self):
        return f"{self.job_title} - {self.company}"


class JobLevel(OrganizationScopedModel):
    """Independent seniority taxonomy."""

    company_id = models.ManyToManyField(
        Company,
        through="JobLevelCompany",
        through_fields=("job_level", "company"),
        related_name="hris_job_levels",
        blank=True,
        verbose_name=_("Company"),
    )
    history = HorillaAuditLog(
        related_name="history_set",
        bases=[HorillaModel],
    )

    class Meta:
        verbose_name = _("Job Level")
        verbose_name_plural = _("Job Levels")

    def __str__(self):
        return str(self.name)

    def get_update_url(self):
        return reverse_lazy("organization-job-level-update", kwargs={"pk": self.pk})

    def get_archive_url(self):
        return reverse_lazy("organization-job-level-archive", kwargs={"pk": self.pk})

    def get_delete_instance(self):
        return self.pk

    def detail_view(self):
        return reverse("organization-job-level-detail", kwargs={"pk": self.pk})

    def actions(self):
        return render_template(
            path="hris_organization/job_level_actions.html",
            context={"instance": self},
        )

    def detail_view_actions(self):
        return render_template(
            path="hris_organization/job_level_detail_actions.html",
            context={"instance": self},
        )


class JobLevelCompany(models.Model):
    """Explicit company scope row for a JobLevel."""

    job_level = models.ForeignKey(
        JobLevel, on_delete=models.CASCADE, related_name="job_level_companies"
    )
    company = models.ForeignKey(
        Company, on_delete=models.CASCADE, related_name="job_level_company_scopes"
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["job_level", "company"],
                name="hris_org_joblevel_company_unique",
            )
        ]

    def __str__(self):
        return f"{self.job_level} - {self.company}"


class Grade(OrganizationScopedModel):
    """Independent career/compensation band taxonomy."""

    company_id = models.ManyToManyField(
        Company,
        through="GradeCompany",
        through_fields=("grade", "company"),
        related_name="hris_grades",
        blank=True,
        verbose_name=_("Company"),
    )
    history = HorillaAuditLog(
        related_name="history_set",
        bases=[HorillaModel],
    )

    class Meta:
        verbose_name = _("Grade")
        verbose_name_plural = _("Grades")

    def __str__(self):
        return str(self.name)

    def get_update_url(self):
        return reverse_lazy("organization-grade-update", kwargs={"pk": self.pk})

    def get_archive_url(self):
        return reverse_lazy("organization-grade-archive", kwargs={"pk": self.pk})

    def get_delete_instance(self):
        return self.pk

    def detail_view(self):
        return reverse("organization-grade-detail", kwargs={"pk": self.pk})

    def actions(self):
        return render_template(
            path="hris_organization/grade_actions.html",
            context={"instance": self},
        )

    def detail_view_actions(self):
        return render_template(
            path="hris_organization/grade_detail_actions.html",
            context={"instance": self},
        )


class GradeCompany(models.Model):
    """Explicit company scope row for a Grade."""

    grade = models.ForeignKey(
        Grade, on_delete=models.CASCADE, related_name="grade_companies"
    )
    company = models.ForeignKey(
        Company, on_delete=models.CASCADE, related_name="grade_company_scopes"
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["grade", "company"],
                name="hris_org_grade_company_unique",
            )
        ]

    def __str__(self):
        return f"{self.grade} - {self.company}"


class PositionTitleMapping(models.Model):
    """Compatibility bridge from an upstream Position to a first-party JobTitle.

    One Position maps to at most one JobTitle. Upstream rows are never modified.
    """

    job_position = models.OneToOneField(
        "base.JobPosition",
        on_delete=models.PROTECT,
        related_name="hris_title_mapping",
        verbose_name=_("Job Position"),
    )
    job_title = models.ForeignKey(
        JobTitle,
        on_delete=models.PROTECT,
        related_name="position_mappings",
        verbose_name=_("Job Title"),
    )
    mapped_at = models.DateTimeField(auto_now_add=True, verbose_name=_("Mapped At"))
    mapped_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        editable=False,
        related_name="hris_position_title_mappings",
        verbose_name=_("Mapped By"),
    )

    class Meta:
        verbose_name = _("Position Title Mapping")
        verbose_name_plural = _("Position Title Mappings")

    def __str__(self):
        return f"{self.job_position} -> {self.job_title}"

    def company_names(self):
        """Effective company scope inherited from the mapped JobTitle."""
        return ", ".join(self.job_title.company_id.values_list("company", flat=True))

    def department_name(self):
        return self.job_position.department_id.department

    def get_update_url(self):
        return reverse_lazy(
            "organization-position-title-mapping-update", kwargs={"pk": self.pk}
        )

    def get_delete_url(self):
        return reverse_lazy(
            "organization-position-title-mapping-delete", kwargs={"pk": self.pk}
        )

    def get_delete_instance(self):
        return self.pk

    def detail_view(self):
        return reverse(
            "organization-position-title-mapping-detail", kwargs={"pk": self.pk}
        )

    def actions(self):
        return render_template(
            path="hris_organization/position_title_mapping_actions.html",
            context={"instance": self},
        )

    def detail_view_actions(self):
        return render_template(
            path="hris_organization/position_title_mapping_detail_actions.html",
            context={"instance": self},
        )
