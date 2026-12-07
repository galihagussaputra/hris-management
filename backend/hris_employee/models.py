"""First-party Employee Management models.

Phase 3C links to upstream employee records instead of replacing them. Feature A
starts with the immutable employee identifier; later features add lifecycle,
organizational assignment, reporting and document metadata records.
"""

from __future__ import annotations

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils.translation import gettext_lazy as _

from base.horilla_company_manager import HorillaCompanyManager

IDENTIFIER_PREFIX = "EMP-"


def build_employee_code(employee_pk: int) -> str:
    """Return the deterministic immutable code for an employee primary key.

    The upstream primary key is already unique and never changes, so deriving
    the business code from it avoids a second sequence and makes backfills
    idempotent. The ``EMP-`` namespace is deliberately distinct from the
    editable ``badge_id`` values.
    """
    if not employee_pk:
        raise ValueError("An employee primary key is required to build a code.")
    return f"{IDENTIFIER_PREFIX}{employee_pk:06d}"


class EmployeeIdentity(models.Model):

    objects = HorillaCompanyManager("employee__employee_work_info__company_id")
    """Immutable, unique business identifier for an upstream Employee.

    ``employee_code`` is generated once and cannot be changed afterwards. The
    row is created automatically for every employee (signal plus a data
    migration for pre-existing rows).
    """

    employee = models.OneToOneField(
        "employee.Employee",
        on_delete=models.CASCADE,
        related_name="hris_identity",
        verbose_name=_("Employee"),
    )
    employee_code = models.CharField(
        max_length=32,
        unique=True,
        editable=False,
        verbose_name=_("Employee Code"),
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_("Created At"))
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        editable=False,
        related_name="hris_created_employee_identities",
        verbose_name=_("Created By"),
    )

    class Meta:
        verbose_name = _("Employee Identity")
        verbose_name_plural = _("Employee Identities")
        ordering = ["employee_id"]

    def __str__(self) -> str:
        return f"{self.employee_code} ({self.employee_id})"

    def _persisted_values(self):
        if self._state.adding or not self.pk:
            return None
        return (
            type(self)
            .objects.filter(pk=self.pk)
            .values_list("employee_code", "employee_id")
            .first()
        )

    def clean(self):
        super().clean()
        if not self.employee_code:
            if not self.employee_id:
                raise ValidationError(
                    {"employee_code": _("An employee is required.")}
                )
            self.employee_code = build_employee_code(self.employee_id)
        persisted = self._persisted_values()
        if persisted is not None:
            code, employee_id = persisted
            if code != self.employee_code:
                raise ValidationError(
                    {"employee_code": _("The employee code cannot be changed.")}
                )
            if employee_id != self.employee_id:
                raise ValidationError(
                    {"employee": _("The linked employee cannot be changed.")}
                )

    def save(self, *args, **kwargs):
        if not self.employee_code:
            if not self.employee_id:
                raise ValidationError({"employee": _("An employee is required.")})
            self.employee_code = build_employee_code(self.employee_id)
        persisted = self._persisted_values()
        if persisted is not None:
            code, employee_id = persisted
            if code != self.employee_code:
                raise ValidationError(
                    {"employee_code": _("The employee code cannot be changed.")}
                )
            if employee_id != self.employee_id:
                raise ValidationError(
                    {"employee": _("The linked employee cannot be changed.")}
                )
        super().save(*args, **kwargs)


# ---------------------------------------------------------------------------
# Feature F — lifecycle
# ---------------------------------------------------------------------------

LIFECYCLE_STATUS_CHOICES = (
    ("draft", _("Draft")),
    ("active", _("Active")),
    ("probation", _("Probation")),
    ("on_leave", _("On Leave")),
    ("notice", _("Notice Period")),
    ("resigned", _("Resigned")),
    ("terminated", _("Terminated")),
)

LOGIN_CAPABLE_STATUSES = ("active", "probation", "on_leave", "notice")


class EmployeeLifecycleStatus(models.Model):

    objects = HorillaCompanyManager("employee__employee_work_info__company_id")
    """Effective-dated employment status history for one employee."""

    employee = models.ForeignKey(
        "employee.Employee",
        on_delete=models.PROTECT,
        related_name="hris_lifecycle_statuses",
        verbose_name=_("Employee"),
    )
    status = models.CharField(
        max_length=20, choices=LIFECYCLE_STATUS_CHOICES, verbose_name=_("Status")
    )
    effective_from = models.DateField(verbose_name=_("Effective From"))
    effective_to = models.DateField(
        null=True, blank=True, verbose_name=_("Effective To")
    )
    reason = models.TextField(blank=True, verbose_name=_("Reason"))
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_("Created At"))
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        editable=False,
        related_name="hris_created_lifecycle_statuses",
        verbose_name=_("Created By"),
    )

    class Meta:
        verbose_name = _("Employee Lifecycle Status")
        verbose_name_plural = _("Employee Lifecycle Statuses")
        ordering = ["employee_id", "-effective_from", "-id"]
        indexes = [models.Index(fields=["employee", "effective_from"])]

    def __str__(self) -> str:
        return f"{self.employee_id}: {self.get_status_display()} from {self.effective_from}"


# ---------------------------------------------------------------------------
# Feature D — organizational assignment
# ---------------------------------------------------------------------------


class EmployeeOrgAssignment(models.Model):

    objects = HorillaCompanyManager("employee__employee_work_info__company_id")
    """Effective-dated organizational assignment history."""

    employee = models.ForeignKey(
        "employee.Employee",
        on_delete=models.PROTECT,
        related_name="hris_org_assignments",
        verbose_name=_("Employee"),
    )
    section = models.ForeignKey(
        "hris_organization.Section",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="employee_assignments",
        verbose_name=_("Section"),
    )
    group = models.ForeignKey(
        "hris_organization.Group",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="employee_assignments",
        verbose_name=_("Group"),
    )
    job_title = models.ForeignKey(
        "hris_organization.JobTitle",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="employee_assignments",
        verbose_name=_("Job Title"),
    )
    job_level = models.ForeignKey(
        "hris_organization.JobLevel",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="employee_assignments",
        verbose_name=_("Job Level"),
    )
    grade = models.ForeignKey(
        "hris_organization.Grade",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="employee_assignments",
        verbose_name=_("Grade"),
    )
    effective_from = models.DateField(verbose_name=_("Effective From"))
    effective_to = models.DateField(
        null=True, blank=True, verbose_name=_("Effective To")
    )
    note = models.TextField(blank=True, verbose_name=_("Note"))
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_("Created At"))
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        editable=False,
        related_name="hris_created_org_assignments",
        verbose_name=_("Created By"),
    )

    class Meta:
        verbose_name = _("Employee Organizational Assignment")
        verbose_name_plural = _("Employee Organizational Assignments")
        ordering = ["employee_id", "-effective_from", "-id"]
        indexes = [models.Index(fields=["employee", "effective_from"])]

    def __str__(self) -> str:
        return f"{self.employee_id} from {self.effective_from}"


# ---------------------------------------------------------------------------
# Feature E — reporting relationship
# ---------------------------------------------------------------------------


class EmployeeReportingAssignment(models.Model):

    objects = HorillaCompanyManager("employee__employee_work_info__company_id")
    """Effective-dated reporting manager history."""

    employee = models.ForeignKey(
        "employee.Employee",
        on_delete=models.PROTECT,
        related_name="hris_reporting_assignments",
        verbose_name=_("Employee"),
    )
    manager = models.ForeignKey(
        "employee.Employee",
        on_delete=models.PROTECT,
        related_name="hris_reporting_as_manager",
        verbose_name=_("Reporting Manager"),
    )
    effective_from = models.DateField(verbose_name=_("Effective From"))
    effective_to = models.DateField(
        null=True, blank=True, verbose_name=_("Effective To")
    )
    note = models.TextField(blank=True, verbose_name=_("Note"))
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_("Created At"))
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        editable=False,
        related_name="hris_created_reporting_assignments",
        verbose_name=_("Created By"),
    )

    class Meta:
        verbose_name = _("Employee Reporting Assignment")
        verbose_name_plural = _("Employee Reporting Assignments")
        ordering = ["employee_id", "-effective_from", "-id"]
        indexes = [models.Index(fields=["employee", "effective_from"])]

    def __str__(self) -> str:
        return f"{self.employee_id} -> {self.manager_id}"


# ---------------------------------------------------------------------------
# Feature G — document metadata
# ---------------------------------------------------------------------------

DOCUMENT_SENSITIVITY_CHOICES = (
    ("internal", _("Internal")),
    ("confidential", _("Confidential")),
    ("restricted", _("Restricted")),
)


class EmployeeDocumentMetadata(models.Model):

    objects = HorillaCompanyManager("employee__employee_work_info__company_id")
    """Sensitivity and integrity metadata attached to an upstream Document."""

    document = models.OneToOneField(
        "horilla_documents.Document",
        on_delete=models.PROTECT,
        related_name="hris_metadata",
        verbose_name=_("Document"),
    )
    employee = models.ForeignKey(
        "employee.Employee",
        on_delete=models.PROTECT,
        related_name="hris_document_metadata",
        verbose_name=_("Employee"),
    )
    category = models.CharField(max_length=50, blank=True, verbose_name=_("Category"))
    sensitivity = models.CharField(
        max_length=20,
        choices=DOCUMENT_SENSITIVITY_CHOICES,
        default="internal",
        verbose_name=_("Sensitivity"),
    )
    checksum = models.CharField(max_length=64, blank=True, verbose_name=_("Checksum"))
    file_size = models.PositiveBigIntegerField(default=0, verbose_name=_("File Size"))
    content_type = models.CharField(
        max_length=100, blank=True, verbose_name=_("Content Type")
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_("Created At"))
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        editable=False,
        related_name="hris_created_document_metadata",
        verbose_name=_("Created By"),
    )

    class Meta:
        verbose_name = _("Employee Document Metadata")
        verbose_name_plural = _("Employee Document Metadata")
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.document_id}: {self.sensitivity}"
