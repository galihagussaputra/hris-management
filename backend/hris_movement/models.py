"""Employee Movement models.

Phase 3D provides a controlled, auditable workflow for changing an employee's
organizational/reporting assignment. It builds on Phase 3C services and does not
modify historical assignment rows directly outside those services.
"""

from __future__ import annotations

from datetime import date

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils.translation import gettext_lazy as _

from base.horilla_company_manager import HorillaCompanyManager
from horilla_views.cbv_methods import render_template


MOVEMENT_TYPE_CHOICES = (
    ("promotion", _("Promotion")),
    ("demotion", _("Demotion")),
    ("department_transfer", _("Department Transfer")),
    ("section_group_transfer", _("Section/Group Transfer")),
    ("job_title_position_change", _("Job Title/Position Change")),
    ("job_level_change", _("Job Level Change")),
    ("grade_change", _("Grade Change")),
    ("reporting_manager_change", _("Reporting Manager Change")),
    ("combined", _("Combined Movement")),
)

STATUS_DRAFT = "draft"
STATUS_SUBMITTED = "submitted"
STATUS_PENDING_APPROVAL = "pending_approval"
STATUS_APPROVED = "approved"
STATUS_REJECTED = "rejected"
STATUS_CANCELLED = "cancelled"
STATUS_PENDING_ACTIVATION = "pending_activation"
STATUS_APPLIED = "applied"
STATUS_FAILED = "failed"

MOVEMENT_STATUS_CHOICES = (
    (STATUS_DRAFT, _("Draft")),
    (STATUS_SUBMITTED, _("Submitted")),
    (STATUS_PENDING_APPROVAL, _("Pending Approval")),
    (STATUS_APPROVED, _("Approved")),
    (STATUS_REJECTED, _("Rejected")),
    (STATUS_CANCELLED, _("Cancelled")),
    (STATUS_PENDING_ACTIVATION, _("Pending Activation")),
    (STATUS_APPLIED, _("Applied")),
    (STATUS_FAILED, _("Activation Failed")),
)

APPROVAL_STATUS_CHOICES = (
    ("pending", _("Pending")),
    ("approved", _("Approved")),
    ("rejected", _("Rejected")),
)


class EmployeeMovement(models.Model):
    objects = HorillaCompanyManager("employee__employee_work_info__company_id")

    employee = models.ForeignKey(
        "employee.Employee",
        on_delete=models.PROTECT,
        related_name="hris_movements",
        verbose_name=_("Employee"),
    )
    movement_type = models.CharField(max_length=40, choices=MOVEMENT_TYPE_CHOICES)
    status = models.CharField(
        max_length=30, choices=MOVEMENT_STATUS_CHOICES, default=STATUS_DRAFT
    )
    reason = models.TextField(blank=True, verbose_name=_("Reason"))
    note = models.TextField(blank=True, verbose_name=_("Note"))
    effective_date = models.DateField(verbose_name=_("Effective Date"))

    # Before snapshot (captured at submit time; editable while draft)
    from_department = models.ForeignKey(
        "base.Department",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="movement_from_department",
    )
    from_section = models.ForeignKey(
        "hris_organization.Section",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="movement_from_section",
    )
    from_group = models.ForeignKey(
        "hris_organization.Group",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="movement_from_group",
    )
    from_job_position = models.ForeignKey(
        "base.JobPosition",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="movement_from_job_position",
    )
    from_job_title = models.ForeignKey(
        "hris_organization.JobTitle",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="movement_from_job_title",
    )
    from_job_level = models.ForeignKey(
        "hris_organization.JobLevel",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="movement_from_job_level",
    )
    from_grade = models.ForeignKey(
        "hris_organization.Grade",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="movement_from_grade",
    )
    from_reporting_manager = models.ForeignKey(
        "employee.Employee",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="movement_from_reporting_manager",
    )

    # Proposed/after values
    to_department = models.ForeignKey(
        "base.Department",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="movement_to_department",
    )
    to_section = models.ForeignKey(
        "hris_organization.Section",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="movement_to_section",
    )
    to_group = models.ForeignKey(
        "hris_organization.Group",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="movement_to_group",
    )
    to_job_position = models.ForeignKey(
        "base.JobPosition",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="movement_to_job_position",
    )
    to_job_title = models.ForeignKey(
        "hris_organization.JobTitle",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="movement_to_job_title",
    )
    to_job_level = models.ForeignKey(
        "hris_organization.JobLevel",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="movement_to_job_level",
    )
    to_grade = models.ForeignKey(
        "hris_organization.Grade",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="movement_to_grade",
    )
    to_reporting_manager = models.ForeignKey(
        "employee.Employee",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="movement_to_reporting_manager",
    )

    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="requested_employee_movements",
    )
    requested_at = models.DateTimeField(null=True, blank=True)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_employee_movements",
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    rejected_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="rejected_employee_movements",
    )
    rejected_at = models.DateTimeField(null=True, blank=True)
    cancelled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="cancelled_employee_movements",
    )
    cancelled_at = models.DateTimeField(null=True, blank=True)
    applied_at = models.DateTimeField(null=True, blank=True)
    applied_org_assignment = models.ForeignKey(
        "hris_employee.EmployeeOrgAssignment",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="source_movements",
    )
    applied_reporting_assignment = models.ForeignKey(
        "hris_employee.EmployeeReportingAssignment",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="source_movements",
    )
    failure_reason = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Employee Movement")
        verbose_name_plural = _("Employee Movements")
        ordering = ["-created_at", "-id"]
        permissions = (("approve_employeemovement", "Can approve employee movements"),)
        indexes = [
            models.Index(fields=["employee", "effective_date"]),
            models.Index(fields=["status", "effective_date"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["employee", "effective_date"],
                condition=models.Q(
                    status__in=[
                        STATUS_DRAFT,
                        STATUS_SUBMITTED,
                        STATUS_PENDING_APPROVAL,
                        STATUS_APPROVED,
                        STATUS_PENDING_ACTIVATION,
                        STATUS_APPLIED,
                        STATUS_FAILED,
                    ]
                ),
                name="hris_movement_one_active_per_employee_effective_date",
            )
        ]

    def __str__(self) -> str:
        return f"{self.employee_id} {self.movement_type} {self.effective_date} ({self.status})"

    @property
    def is_due(self) -> bool:
        return bool(self.effective_date and self.effective_date <= date.today())

    def actions(self):
        return render_template(
            path="hris_movement/movement_actions.html",
            context={"instance": self},
        )

    def clean(self):
        if self.to_reporting_manager_id and self.employee_id and self.to_reporting_manager_id == self.employee_id:
            raise ValidationError({"to_reporting_manager": _("Reporting manager cannot be the employee.")})


class EmployeeMovementApproval(models.Model):
    movement = models.ForeignKey(
        EmployeeMovement,
        on_delete=models.CASCADE,
        related_name="approvals",
    )
    approver = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="employee_movement_approvals",
    )
    status = models.CharField(max_length=20, choices=APPROVAL_STATUS_CHOICES, default="pending")
    comment = models.TextField(blank=True)
    decided_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]
        verbose_name = _("Employee Movement Approval")
        verbose_name_plural = _("Employee Movement Approvals")
