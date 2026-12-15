"""Services for Employee Movement (Phase 3D).

This is the authoritative business layer for movement validation, workflow,
and effective-date activation. It reuses Phase 3C/3B services where possible.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from employee.models import Employee, EmployeeWorkInformation
from hris_employee.models import EmployeeOrgAssignment, EmployeeReportingAssignment
from hris_employee.services import (
    save_org_assignment,
    save_reporting_assignment,
)

from hris_employee.services import current_lifecycle


from .models import (
    EmployeeMovement,
    EmployeeMovementApproval,
    STATUS_APPLIED,
    STATUS_APPROVED,
    STATUS_CANCELLED,
    STATUS_DRAFT,
    STATUS_FAILED,
    STATUS_PENDING_ACTIVATION,
    STATUS_PENDING_APPROVAL,
    STATUS_REJECTED,
    STATUS_SUBMITTED,
)


OPEN_STATUSES = {
    STATUS_DRAFT,
    STATUS_SUBMITTED,
    STATUS_PENDING_APPROVAL,
    STATUS_APPROVED,
    STATUS_PENDING_ACTIVATION,
}

# Decision A: one effective movement per employee per calendar date.
# Rejected/cancelled requests do not block replacement; all other statuses do,
# including failed (unresolved, but retry/cancel remains possible on that row).
DATE_BLOCKING_STATUSES = {
    STATUS_DRAFT,
    STATUS_SUBMITTED,
    STATUS_PENDING_APPROVAL,
    STATUS_APPROVED,
    STATUS_PENDING_ACTIVATION,
    STATUS_APPLIED,
    STATUS_FAILED,
}

SAME_DATE_MOVEMENT_ERROR = _(
    "Only one employee movement is allowed per effective date. "
    "Combine all changes for the same effective date into one movement request."
)

# Decision B: lifecycle eligibility as of movement effective date.
MOVEMENT_ALLOWED_LIFECYCLE_STATUSES = {"probation", "active", "on_leave"}
MOVEMENT_BLOCKED_LIFECYCLE_STATUSES = {"draft", "resigned", "terminated"}


def _user_is_admin(actor) -> bool:
    return bool(actor and (getattr(actor, "is_superuser", False) or actor.has_perm("hris_movement.change_employeemovement") or actor.has_perm("hris_movement.add_employeemovement")))


def _require_manage_perm(actor):
    if not actor or not getattr(actor, "is_authenticated", False):
        raise ValidationError(_("Authentication is required."))
    if not (getattr(actor, "is_superuser", False) or actor.has_perm("hris_movement.change_employeemovement")):
        raise ValidationError(_("You do not have permission to manage employee movements."))


def _require_approve_perm(actor):
    if not actor or not getattr(actor, "is_authenticated", False):
        raise ValidationError(_("Authentication is required."))
    if not (getattr(actor, "is_superuser", False) or actor.has_perm("hris_movement.approve_employeemovement") or actor.has_perm("hris_movement.change_employeemovement")):
        raise ValidationError(_("You do not have permission to approve employee movements."))


def _work_info(employee):
    return getattr(employee, "employee_work_info", None)


def _current_org(employee):
    return (
        EmployeeOrgAssignment.objects.filter(employee=employee)
        .order_by("-effective_from", "-id")
        .first()
    )


def _current_reporting(employee):
    return (
        EmployeeReportingAssignment.objects.filter(employee=employee)
        .order_by("-effective_from", "-id")
        .first()
    )


def capture_before_snapshot(movement: EmployeeMovement) -> EmployeeMovement:
    employee = movement.employee
    work = _work_info(employee)
    org = _current_org(employee)
    reporting = _current_reporting(employee)
    movement.from_department_id = work.department_id_id if work and work.department_id_id else None
    movement.from_job_position_id = work.job_position_id_id if work and work.job_position_id_id else None
    movement.from_job_title_id = org.job_title_id if org else None
    movement.from_section_id = org.section_id if org else None
    movement.from_group_id = org.group_id if org else None
    movement.from_job_level_id = org.job_level_id if org else None
    movement.from_grade_id = org.grade_id if org else None
    movement.from_reporting_manager_id = (
        reporting.manager_id if reporting and reporting.manager_id else (work.reporting_manager_id_id if work and work.reporting_manager_id_id else None)
    )
    return movement


def _has_any_target(movement: EmployeeMovement) -> bool:
    return any(
        getattr(movement, name) is not None
        for name in (
            "to_department",
            "to_section",
            "to_group",
            "to_job_position",
            "to_job_title",
            "to_job_level",
            "to_grade",
            "to_reporting_manager",
        )
    )


def _validate_target_company(movement: EmployeeMovement):
    company = movement.employee.get_company()
    errors = {}
    if not company:
        raise ValidationError({"employee": _("Employee has no company/work information.")})
    # department (company_id is a m2m on the upstream model)
    dept = movement.to_department
    if dept is not None:
        dept_companies = getattr(dept, "company_id", None)
        if hasattr(dept_companies, "filter") and not dept_companies.filter(
            id=company.id
        ).exists():
            errors["to_department"] = _(
                "Target department belongs to a different company."
            )
    # section/group/job_title/job_level/grade have company_id m2m in org models
    def _check_org_obj(field, label):
        obj = getattr(movement, field)
        if not obj:
            return
        if hasattr(obj, "company_id") and not obj.company_id.filter(id=company.id).exists():
            errors[field] = _("%(label)s belongs to a different company.") % {"label": label}
    _check_org_obj("to_section", _("Section"))
    _check_org_obj("to_group", _("Group"))
    _check_org_obj("to_job_title", _("Job Title"))
    _check_org_obj("to_job_level", _("Job Level"))
    _check_org_obj("to_grade", _("Grade"))
    # job position
    pos = movement.to_job_position
    if pos and hasattr(pos, "company_id") and not pos.company_id.filter(id=company.id).exists():
        errors["to_job_position"] = _("Job position belongs to a different company.")
    # hierarchy consistency
    section = movement.to_section
    group = movement.to_group
    job_title = movement.to_job_title
    if section and dept and getattr(section, "department_id_id", None) != dept.id:
        errors["to_section"] = _("Section does not belong to the selected department.")
    if group:
        if section and group.section_id_id != section.id:
            errors["to_group"] = _("Group does not belong to the selected section.")
        elif dept and group.section_id.department_id_id != dept.id:
            errors["to_group"] = _(
                "Group does not belong to the selected department."
            )
    if job_title and group and job_title.group_id_id != group.id:
        errors["to_job_title"] = _(
            "Job title does not belong to the selected group."
        )
    # reporting manager company
    mgr = movement.to_reporting_manager
    if mgr is not None:
        if mgr.pk == movement.employee_id:
            errors["to_reporting_manager"] = _("Reporting manager cannot be the employee.")
        mgr_company = mgr.get_company()
        if mgr_company is None or mgr_company.id != company.id:
            errors["to_reporting_manager"] = _("Reporting manager must belong to the same company.")
    # active targets
    def _check_active(field, label):
        obj = getattr(movement, field)
        if obj is None:
            return
        if hasattr(obj, "is_active") and not obj.is_active:
            errors[field] = _("%(label)s is not active.") % {"label": label}
    for f, l in [("to_section","Section"),("to_group","Group"),("to_job_title","Job Title"),("to_job_level","Job Level"),("to_grade","Grade"),("to_job_position","Job Position")]:
        _check_active(f, l)
    if mgr is not None and hasattr(mgr, "is_active") and not mgr.is_active:
        errors["to_reporting_manager"] = _("Reporting manager is not active.")
    if errors:
        raise ValidationError(errors)


def _validate_no_conflicting_open_request(movement: EmployeeMovement, *, lock=False):
    qs = EmployeeMovement.objects.filter(
        employee=movement.employee,
        effective_date=movement.effective_date,
        status__in=DATE_BLOCKING_STATUSES,
    )
    if movement.pk:
        qs = qs.exclude(pk=movement.pk)
    if lock:
        qs = qs.select_for_update()
    conflict = qs.first()
    if conflict is not None:
        if conflict.status == STATUS_FAILED:
            raise ValidationError(
                {
                    "effective_date": _(
                        "Only one employee movement is allowed per effective date. "
                        "A failed movement already exists for this employee and date; "
                        "retry or cancel that movement before creating a replacement."
                    )
                }
            )
        raise ValidationError({"effective_date": SAME_DATE_MOVEMENT_ERROR})


def _validate_lifecycle_eligibility(movement: EmployeeMovement):
    """Enforce approved lifecycle eligibility as of the movement effective date.

    Uses Phase 3C EmployeeLifecycleStatus (effective-dated) as the source of
    truth. Missing/ambiguous/unsupported states fail safely.
    """
    if not movement.employee_id or not movement.effective_date:
        return
    lifecycle = current_lifecycle(movement.employee, on_date=movement.effective_date)
    if lifecycle is None:
        raise ValidationError(
            {
                "employee": _(
                    "Employee lifecycle status is missing for the movement effective date; "
                    "movement cannot proceed."
                )
            }
        )
    status = lifecycle.status
    if status in MOVEMENT_ALLOWED_LIFECYCLE_STATUSES:
        return
    if status in MOVEMENT_BLOCKED_LIFECYCLE_STATUSES:
        labels = {
            "draft": _("Draft / not yet active"),
            "resigned": _("Resigned"),
            "terminated": _("Terminated"),
        }
        label = labels.get(status, status)
        raise ValidationError(
            {
                "employee": _(
                    "Employee lifecycle status '%(status)s' is not eligible for movement "
                    "on the selected effective date."
                )
                % {"status": label}
            }
        )
    raise ValidationError(
        {
            "employee": _(
                "Employee lifecycle status '%(status)s' is not supported for movement "
                "eligibility; movement cannot proceed."
            )
            % {"status": status}
        }
    )


def validate_movement(movement: EmployeeMovement, *, for_submit=False, lock_conflicts=False):
    errors = {}
    if not movement.employee_id:
        errors["employee"] = _("Employee is required.")
    if not movement.effective_date:
        errors["effective_date"] = _("Effective date is required.")
    if movement.employee_id:
        work = _work_info(movement.employee)
        if work is None or not getattr(work, "company_id", None):
            errors["employee"] = _("Employee has no company/work information.")
    if for_submit:
        if not movement.movement_type:
            errors["movement_type"] = _("Movement type is required.")
        if not _has_any_target(movement):
            errors["__all__"] = _("At least one target assignment change is required.")
    if movement.to_reporting_manager_id and movement.employee_id and movement.to_reporting_manager_id == movement.employee_id:
        errors["to_reporting_manager"] = _("Reporting manager cannot be the employee.")
    if errors:
        raise ValidationError(errors)
    _validate_lifecycle_eligibility(movement)
    _validate_target_company(movement)
    _validate_no_conflicting_open_request(movement, lock=lock_conflicts)


@transaction.atomic
def create_movement(*, actor, **data) -> EmployeeMovement:
    _require_manage_perm(actor)
    movement = EmployeeMovement(**data)
    if not movement.employee_id:
        raise ValidationError({"employee": _("Employee is required.")})
    # Serialize per-employee movement creation to prevent same-date race.
    Employee.objects.select_for_update().get(pk=movement.employee_id)
    if actor and getattr(actor, "is_authenticated", False):
        movement.requested_by = actor
    capture_before_snapshot(movement)
    validate_movement(movement, for_submit=False, lock_conflicts=True)
    movement.full_clean(exclude=["requested_at", "approved_by", "approved_at", "rejected_by", "rejected_at", "cancelled_by", "cancelled_at", "applied_at", "applied_org_assignment", "applied_reporting_assignment", "failure_reason"])
    try:
        movement.save()
    except IntegrityError as exc:
        raise ValidationError({"effective_date": SAME_DATE_MOVEMENT_ERROR}) from exc
    return movement


@transaction.atomic
def update_draft_movement(movement: EmployeeMovement, *, actor, **data) -> EmployeeMovement:
    _require_manage_perm(actor)
    movement = EmployeeMovement.objects.select_for_update().get(pk=movement.pk)
    if movement.status != STATUS_DRAFT:
        raise ValidationError(_("Only draft movements can be edited."))
    for k, v in data.items():
        setattr(movement, k, v)
    capture_before_snapshot(movement)
    validate_movement(movement, for_submit=False, lock_conflicts=True)
    try:
        movement.save()
    except IntegrityError as exc:
        raise ValidationError({"effective_date": SAME_DATE_MOVEMENT_ERROR}) from exc
    return movement


def _effective_assignment_changes(movement: EmployeeMovement):
    """Return (org_payload, manager_id_or_none_marker) to apply."""
    work = _work_info(movement.employee)
    org = _current_org(movement.employee)
    dept = movement.to_department_id or getattr(work, "department_id", None)
    job_position = movement.to_job_position if movement.to_job_position_id else getattr(work, "job_position", None)
    section = movement.to_section or getattr(org, "section", None)
    group = movement.to_group or getattr(org, "group", None)
    job_title = movement.to_job_title or getattr(org, "job_title", None)
    job_level = movement.to_job_level or getattr(org, "job_level", None)
    grade = movement.to_grade or getattr(org, "grade", None)
    reporting = _current_reporting(movement.employee)
    manager = movement.to_reporting_manager if movement.to_reporting_manager_id else (getattr(reporting, "manager", None) or getattr(work, "reporting_manager", None))

    org_changed = any(getattr(movement, f) is not None for f in (
        "to_department_id", "to_section_id", "to_group_id", "to_job_position_id", "to_job_title_id", "to_job_level_id", "to_grade_id"
    ))
    manager_changed = movement.to_reporting_manager_id is not None
    return {
        "department": dept,
        "job_position": job_position,
        "section": section,
        "group": group,
        "job_title": job_title,
        "job_level": job_level,
        "grade": grade,
    }, (manager if manager_changed or reporting else None), org_changed, manager_changed


@transaction.atomic
def submit_movement(movement: EmployeeMovement, *, actor) -> EmployeeMovement:
    _require_manage_perm(actor)
    movement = EmployeeMovement.objects.select_for_update().get(pk=movement.pk)
    if movement.status != STATUS_DRAFT:
        raise ValidationError(_("Only draft movements can be submitted."))
    capture_before_snapshot(movement)
    validate_movement(movement, for_submit=True, lock_conflicts=True)
    movement.status = STATUS_PENDING_APPROVAL
    movement.requested_by = movement.requested_by or actor
    movement.requested_at = timezone.now()
    movement.failure_reason = ""
    movement.save()
    EmployeeMovementApproval.objects.get_or_create(movement=movement, status="pending", defaults={"approver": None})
    return movement


@transaction.atomic
def approve_movement(movement: EmployeeMovement, *, actor, comment="") -> EmployeeMovement:
    _require_approve_perm(actor)
    movement = EmployeeMovement.objects.select_for_update().get(pk=movement.pk)
    if movement.status != STATUS_PENDING_APPROVAL:
        raise ValidationError(_("Only pending movements can be approved."))
    # prevent self-approval by requester unless superuser
    if not getattr(actor, "is_superuser", False) and movement.requested_by_id and movement.requested_by_id == actor.id:
        raise ValidationError(_("Requester cannot approve their own movement."))
    capture_before_snapshot(movement)
    validate_movement(movement, for_submit=True, lock_conflicts=True)
    approval = movement.approvals.filter(status="pending").first()
    if approval is None:
        approval = EmployeeMovementApproval.objects.create(movement=movement)
    approval.approver = actor
    approval.status = "approved"
    approval.comment = comment or ""
    approval.decided_at = timezone.now()
    approval.save()

    movement.approved_by = actor
    movement.approved_at = timezone.now()
    movement.status = STATUS_APPROVED
    movement.save()
    # apply immediately if effective date is today or past; otherwise pending activation
    if movement.effective_date <= date.today():
        return apply_movement(movement, actor=actor)
    movement.status = STATUS_PENDING_ACTIVATION
    movement.save(update_fields=["status", "updated_at"])
    return movement


@transaction.atomic
def reject_movement(movement: EmployeeMovement, *, actor, comment="") -> EmployeeMovement:
    _require_approve_perm(actor)
    movement = EmployeeMovement.objects.select_for_update().get(pk=movement.pk)
    if movement.status != STATUS_PENDING_APPROVAL:
        raise ValidationError(_("Only pending movements can be rejected."))
    approval = movement.approvals.filter(status="pending").first()
    if approval is None:
        approval = EmployeeMovementApproval.objects.create(movement=movement)
    approval.approver = actor
    approval.status = "rejected"
    approval.comment = comment or ""
    approval.decided_at = timezone.now()
    approval.save()
    movement.rejected_by = actor
    movement.rejected_at = timezone.now()
    movement.status = STATUS_REJECTED
    movement.save()
    return movement


@transaction.atomic
def cancel_movement(movement: EmployeeMovement, *, actor, comment="") -> EmployeeMovement:
    _require_manage_perm(actor)
    movement = EmployeeMovement.objects.select_for_update().get(pk=movement.pk)
    if movement.status == STATUS_APPLIED:
        raise ValidationError(_("Applied movements cannot be cancelled."))
    if movement.status not in {STATUS_DRAFT, STATUS_SUBMITTED, STATUS_PENDING_APPROVAL, STATUS_PENDING_ACTIVATION, STATUS_APPROVED, STATUS_FAILED}:
        raise ValidationError(_("This movement cannot be cancelled in its current state."))
    movement.status = STATUS_CANCELLED
    movement.cancelled_by = actor
    movement.cancelled_at = timezone.now()
    if comment:
        movement.note = (movement.note + "\n" if movement.note else "") + f"Cancelled: {comment}"
    movement.save()
    return movement


@transaction.atomic
def apply_movement(movement: EmployeeMovement, *, actor=None) -> EmployeeMovement:
    """Apply an approved movement. Idempotent and transaction-safe."""
    movement = EmployeeMovement.objects.select_for_update().get(pk=movement.pk)
    if movement.status == STATUS_APPLIED:
        return movement
    if movement.status not in {STATUS_APPROVED, STATUS_PENDING_ACTIVATION, STATUS_FAILED}:
        raise ValidationError(_("Only approved/pending-activation movements can be applied."))
    if movement.effective_date > date.today():
        movement.status = STATUS_PENDING_ACTIVATION
        movement.save(update_fields=["status", "updated_at"])
        return movement

    # lock employee row to serialize activation
    Employee.objects.select_for_update().get(pk=movement.employee_id)
    validate_movement(movement, for_submit=True, lock_conflicts=True)

    try:
        org_payload, manager, org_changed, manager_changed = _effective_assignment_changes(movement)
        org_row = None
        reporting_row = None
        # Apply work-info changes (department/job_position) when requested.
        work_info_changes = {}
        if movement.to_department_id:
            work_info_changes["department_id"] = movement.to_department
        if movement.to_job_position_id:
            work_info_changes["job_position_id"] = movement.to_job_position
        if work_info_changes:
            from hris_employee.services import update_employee_employment
            update_employee_employment(movement.employee, work_info_changes, actor=actor)

        if org_changed:
            current_org = (
                EmployeeOrgAssignment.objects.select_for_update()
                .filter(employee=movement.employee, effective_to__isnull=True)
                .order_by("-effective_from", "-id")
                .first()
            )
            if current_org is not None and movement.effective_date <= current_org.effective_from:
                raise ValidationError(
                    {
                        "effective_date": _(
                            "Cannot apply this movement because the employee already has an organizational assignment effective on %(date)s. "
                            "Same-date assignment changes must be combined into one movement; resolve the existing assignment conflict manually before retrying."
                        )
                        % {"date": current_org.effective_from}
                    }
                )
            org_row = save_org_assignment(
                movement.employee,
                {
                    "effective_from": movement.effective_date,
                    "section": org_payload["section"],
                    "group": org_payload["group"],
                    "job_title": org_payload["job_title"],
                    "job_level": org_payload["job_level"],
                    "grade": org_payload["grade"],
                    "note": f"Applied from movement #{movement.pk}",
                },
                actor=actor,
            )
        if manager_changed and movement.to_reporting_manager_id:
            current_reporting = (
                EmployeeReportingAssignment.objects.select_for_update()
                .filter(employee=movement.employee, effective_to__isnull=True)
                .order_by("-effective_from", "-id")
                .first()
            )
            if current_reporting is not None and movement.effective_date <= current_reporting.effective_from:
                raise ValidationError(
                    {
                        "effective_date": _(
                            "Cannot apply this movement because the employee already has a reporting assignment effective on %(date)s. "
                            "Same-date reporting changes must be combined into one movement; resolve the existing assignment conflict manually before retrying."
                        )
                        % {"date": current_reporting.effective_from}
                    }
                )
            reporting_row = save_reporting_assignment(
                movement.employee,
                movement.to_reporting_manager,
                {
                    "effective_from": movement.effective_date,
                    "note": f"Applied from movement #{movement.pk}",
                },
                actor=actor,
            )
        movement.applied_org_assignment = org_row
        movement.applied_reporting_assignment = reporting_row
        movement.status = STATUS_APPLIED
        movement.applied_at = timezone.now()
        movement.failure_reason = ""
        movement.save()
        return movement
    except Exception as exc:
        # failure inside atomic() will rollback assignment writes; mark failure in a separate tx
        raise


def apply_due_movements(*, actor=None, as_of=None) -> dict:
    """Apply all due approved movements. Safe to run repeatedly."""
    as_of = as_of or date.today()
    due_ids = list(
        EmployeeMovement.objects.filter(
            status__in=[STATUS_APPROVED, STATUS_PENDING_ACTIVATION, STATUS_FAILED],
            effective_date__lte=as_of,
        ).order_by("effective_date", "id").values_list("id", flat=True)
    )
    applied = []
    failed = []
    for movement_id in due_ids:
        try:
            movement = EmployeeMovement.objects.get(pk=movement_id)
            movement = apply_movement(movement, actor=actor)
            if movement.status == STATUS_APPLIED:
                applied.append(movement_id)
        except Exception as exc:
            EmployeeMovement.objects.filter(pk=movement_id).exclude(status=STATUS_APPLIED).update(
                status=STATUS_FAILED,
                failure_reason=str(exc),
                updated_at=timezone.now(),
            )
            failed.append({"id": movement_id, "error": str(exc)})
    return {"applied": applied, "failed": failed, "as_of": str(as_of)}
