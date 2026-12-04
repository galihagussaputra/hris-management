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
