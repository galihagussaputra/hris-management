"""Business services for Employee Management.

Services are the authoritative validation layer for both web and API. Feature A
exposes only the identity service; later features append their own services.
"""

from __future__ import annotations

from datetime import date, timedelta

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils.translation import gettext_lazy as _

from employee.models import Employee, EmployeeWorkInformation, phone_validator

from .models import (
    DOCUMENT_SENSITIVITY_CHOICES,
    LIFECYCLE_STATUS_CHOICES,
    LOGIN_CAPABLE_STATUSES,
    EmployeeDocumentMetadata,
    EmployeeIdentity,
    EmployeeLifecycleStatus,
    EmployeeOrgAssignment,
    EmployeeReportingAssignment,
    build_employee_code,
)


def ensure_employee_identity(employee, actor=None) -> EmployeeIdentity:
    """Return the employee's immutable identity, creating it if needed.

    Safe to call repeatedly (signal, API read, command). If the derived code is
    already taken by a different employee, a deterministic suffix is tried so a
    manual row cannot make automatic provisioning fail.
    """
    if employee is None or not getattr(employee, "pk", None):
        raise ValueError("A saved employee is required.")

    existing = EmployeeIdentity.objects.filter(employee=employee).first()
    if existing is not None:
        return existing

    base_code = build_employee_code(employee.pk)
    candidates = [base_code] + [f"{base_code}-{i}" for i in range(2, 100)]
    for code in candidates:
        try:
            with transaction.atomic():
                return EmployeeIdentity.objects.create(
                    employee=employee,
                    employee_code=code,
                    created_by=actor,
                )
        except IntegrityError:
            # Either another worker created the row, or the code is occupied.
            existing = EmployeeIdentity.objects.filter(employee=employee).first()
            if existing is not None:
                return existing
            continue
    raise IntegrityError("Unable to allocate an employee code.")


# ---------------------------------------------------------------------------
# Feature B — personal / contact data
# ---------------------------------------------------------------------------

PERSONAL_CONTACT_FIELDS = (
    "employee_profile",
    "phone",
    "address",
    "country",
    "state",
    "city",
    "zip",
    "dob",
    "gender",
    "qualification",
    "experience",
    "marital_status",
    "children",
    "emergency_contact",
    "emergency_contact_name",
    "emergency_contact_relation",
)

_EMERGENCY_FIELDS = (
    "emergency_contact",
    "emergency_contact_name",
    "emergency_contact_relation",
)


def _value(data, instance, name):
    if name in data:
        return data[name]
    return getattr(instance, name, None)


def _as_date(value):
    if value is None or value == "" or isinstance(value, date):
        return value
    from django.utils.dateparse import parse_date

    return parse_date(str(value))


def validate_personal_contact(data, instance=None):
    """Validate personal/contact data before it is written.

    Only fields present in ``data`` are checked, so an unrelated edit is not
    blocked by legacy partial data already stored on the employee.
    """
    errors = {}
    if "phone" in data and data["phone"]:
        try:
            phone_validator(data["phone"])
        except ValidationError as exc:
            errors["phone"] = list(exc.messages)

    if "dob" in data and data["dob"]:
        dob = _as_date(data["dob"])
        if dob is None:
            errors["dob"] = [_("Enter a valid date.")]
        elif dob > date.today():
            errors["dob"] = [_("Date of birth cannot be in the future.")]
        elif dob < date(1900, 1, 1):
            errors["dob"] = [_("Date of birth is not plausible.")]

    if "emergency_contact" in data and data["emergency_contact"]:
        try:
            phone_validator(data["emergency_contact"])
        except ValidationError as exc:
            errors["emergency_contact"] = list(exc.messages)

    if any(field in data for field in _EMERGENCY_FIELDS):
        for field in _EMERGENCY_FIELDS:
            if _value(data, instance, field) in (None, ""):
                errors.setdefault(field, [_("Complete all emergency contact fields.")])

    if errors:
        raise ValidationError(errors)
    return data


def update_employee_personal(employee, data, actor=None):
    """Apply validated personal/contact changes under a row lock."""
    validate_personal_contact(data, employee)
    with transaction.atomic():
        locked = Employee.objects.select_for_update().get(pk=employee.pk)
        for field in PERSONAL_CONTACT_FIELDS:
            if field in data:
                setattr(locked, field, data[field])
        locked.save()
    return locked


# ---------------------------------------------------------------------------
# Feature C — employment data (upstream EmployeeWorkInformation)
# ---------------------------------------------------------------------------

EMPLOYMENT_UPDATE_FIELDS = (
    "department_id",
    "job_position_id",
    "job_role_id",
    "shift_id",
    "work_type_id",
    "employee_type_id",
    "location",
    "email",
    "mobile",
    "date_joining",
    "contract_end_date",
)

_EMPLOYMENT_SCOPE_FIELDS = (
    "department_id",
    "job_position_id",
    "job_role_id",
    "shift_id",
    "work_type_id",
    "employee_type_id",
)


def _node_company_ids(node):
    companies = getattr(node, "company_id", None)
    if companies is None or not hasattr(companies, "values_list"):
        return set()
    return set(companies.values_list("id", flat=True))


def validate_employment(data, instance=None, employee=None):
    """Validate employment dates, pay and company scope."""
    errors = {}
    date_joining = _as_date(_value(data, instance, "date_joining"))
    contract_end = _as_date(_value(data, instance, "contract_end_date"))
    if date_joining and contract_end and contract_end < date_joining:
        errors["contract_end_date"] = [
            _("Contract end date must be on or after the joining date.")
        ]

    for field in ("basic_salary", "salary_hour"):
        value = _value(data, instance, field)
        if value is not None and value < 0:
            errors[field] = [_("This value cannot be negative.")]

    company = employee.get_company() if employee is not None else None
    if company is not None:
        for field in _EMPLOYMENT_SCOPE_FIELDS:
            node = data.get(field)
            if node is None:
                continue
            node_companies = _node_company_ids(node)
            if node_companies and company.pk not in node_companies:
                errors[field] = [
                    _("This value is outside the employee's company.")
                ]

    if errors:
        raise ValidationError(errors)
    return data


def update_employee_employment(employee, data, actor=None):
    """Apply employment changes to the upstream work-information row."""
    with transaction.atomic():
        locked_employee = Employee.objects.select_for_update().get(pk=employee.pk)
        work_info = (
            EmployeeWorkInformation.objects.select_for_update()
            .filter(employee_id=locked_employee)
            .first()
        )
        if work_info is None:
            raise ValidationError(
                {"employee": _("This employee has no work information record.")}
            )
        validate_employment(data, work_info, locked_employee)
        for field in EMPLOYMENT_UPDATE_FIELDS:
            if field in data:
                setattr(work_info, field, data[field])
        work_info.save()
    return work_info


# ---------------------------------------------------------------------------
# Shared helpers for effective-dated features
# ---------------------------------------------------------------------------


def _parse_date(value, field, errors):
    if value in (None, ""):
        return None
    parsed = _as_date(value)
    if parsed is None:
        errors.setdefault(field, [_("Enter a valid date.")])
    return parsed


def _close_open_rows(model, employee, effective_from, today=None):
    """End the currently open row the day before a new one starts.

    Returns the open row when the requested start would overlap it, so callers
    can reject rather than silently rewrite history. Future-dated rows are
    rejected because this phase does not implement scheduled activation.
    """
    today = today or date.today()
    if effective_from > today:
        raise ValidationError(
            {"effective_from": [_("Future-dated effective dates are not supported yet.")]}
        )
    open_row = (
        model.objects.select_for_update()
        .filter(employee=employee, effective_to__isnull=True)
        .order_by("-effective_from", "-id")
        .first()
    )
    if open_row is None:
        return None
    if effective_from <= open_row.effective_from:
        return open_row
    open_row.effective_to = effective_from - timedelta(days=1)
    open_row.save(update_fields=["effective_to"])
    return None


def _active_node_error(node, field, errors):
    if node is not None and not getattr(node, "is_active", True):
        errors.setdefault(field, [_("Only active records can be assigned.")])


def _company_scope_error(node, company, field, errors):
    if node is None or company is None:
        return
    companies = _node_company_ids(node)
    if companies and company.pk not in companies:
        errors.setdefault(field, [_("This value is outside the employee's company.")])


# ---------------------------------------------------------------------------
# Feature D — organizational assignment
# ---------------------------------------------------------------------------

ORG_ASSIGNMENT_NODE_FIELDS = ("section", "group", "job_title", "job_level", "grade")


def _mapped_job_title(employee):
    position = getattr(
        getattr(employee, "employee_work_info", None), "job_position_id", None
    )
    if position is None:
        return None
    mapping = getattr(position, "hris_title_mapping", None)
    return getattr(mapping, "job_title", None)


def validate_org_assignment(data, employee):
    """Validate hierarchy, company scope, archive state and position mapping."""
    errors = {}
    effective_from = _parse_date(
        data.get("effective_from", date.today()), "effective_from", errors
    )
    effective_to = _parse_date(data.get("effective_to"), "effective_to", errors)
    if effective_from and effective_to and effective_to < effective_from:
        errors["effective_to"] = [
            _("Effective to must be on or after effective from.")
        ]

    nodes = {field: data.get(field) for field in ORG_ASSIGNMENT_NODE_FIELDS}
    company = employee.get_company() if employee is not None else None

    for field, node in nodes.items():
        _active_node_error(node, field, errors)
        _company_scope_error(node, company, field, errors)

    section, group = nodes["section"], nodes["group"]
    job_title = nodes["job_title"]
    if section is not None and group is not None and group.section_id_id != section.pk:
        errors["group"] = [_("The group does not belong to the selected section.")]
    if group is not None and job_title is not None and job_title.group_id_id != group.pk:
        errors["job_title"] = [_("The job title does not belong to the selected group.")]

    mapped = _mapped_job_title(employee) if employee is not None else None
    if mapped is not None:
        if job_title is not None and job_title.pk != mapped.pk:
            errors["job_title"] = [
                _("The job title must match the employee's position mapping.")
            ]
        elif job_title is None:
            data["job_title"] = mapped

    if errors:
        raise ValidationError(errors)
    return data


def save_org_assignment(employee, data, actor=None):
    """Create a new effective organizational assignment row."""
    with transaction.atomic():
        locked = Employee.objects.select_for_update().get(pk=employee.pk)
        payload = dict(data)
        validate_org_assignment(payload, locked)
        effective_from = _as_date(payload.get("effective_from") or date.today())
        overlap = _close_open_rows(EmployeeOrgAssignment, locked, effective_from)
        if overlap is not None:
            raise ValidationError(
                {
                    "effective_from": [
                        _(
                            "A new assignment must start after the current "
                            "assignment's effective date."
                        )
                    ]
                }
            )
        assignment = EmployeeOrgAssignment(
            employee=locked,
            effective_from=effective_from,
            effective_to=_as_date(payload.get("effective_to")),
            note=payload.get("note") or "",
            created_by=actor,
        )
        for field in ORG_ASSIGNMENT_NODE_FIELDS:
            setattr(assignment, field, payload.get(field))
        assignment.full_clean()
        assignment.save()
    return assignment


# ---------------------------------------------------------------------------
# Feature E — reporting relationship
# ---------------------------------------------------------------------------


def _reporting_chain(employee):
    """Return manager ids reachable from ``employee`` without infinite loops."""
    seen = set()
    current = employee
    while current is not None and current.pk not in seen:
        seen.add(current.pk)
        manager = current.get_reporting_manager()
        if manager is None:
            open_assignment = (
                current.hris_reporting_assignments.filter(effective_to__isnull=True)
                .order_by("-effective_from", "-id")
                .first()
            )
            manager = open_assignment.manager if open_assignment else None
        if manager is None:
            break
        current = manager
    return seen


def validate_reporting_assignment(employee, manager, effective_from=None):
    errors = {}
    if manager is None:
        errors["manager"] = [_("A reporting manager is required.")]
    elif employee is not None and manager.pk == employee.pk:
        errors["manager"] = [_("An employee cannot report to themselves.")]
    else:
        if not manager.is_active:
            errors["manager"] = [_("The reporting manager must be active.")]
        employee_company = employee.get_company() if employee is not None else None
        manager_company = manager.get_company()
        if (
            employee_company is not None
            and manager_company is not None
            and employee_company.pk != manager_company.pk
        ):
            errors["manager"] = [
                _("The reporting manager must belong to the same company.")
            ]
        if employee is not None and employee.pk in _reporting_chain(manager):
            errors["manager"] = [_("This reporting line would create a cycle.")]
    if effective_from is not None and effective_from > date.today():
        errors["effective_from"] = [_("Future-dated effective dates are not supported yet.")]
    if errors:
        raise ValidationError(errors)
    return manager


def save_reporting_assignment(employee, manager, data=None, actor=None):
    """Record a new reporting relationship and project the current manager."""
    data = data or {}
    with transaction.atomic():
        locked = Employee.objects.select_for_update().get(pk=employee.pk)
        manager = (
            Employee.objects.select_for_update().get(pk=manager.pk)
            if manager is not None
            else None
        )
        validate_reporting_assignment(locked, manager)
        effective_from = _as_date(data.get("effective_from") or date.today())
        overlap = _close_open_rows(
            EmployeeReportingAssignment, locked, effective_from
        )
        if overlap is not None:
            raise ValidationError(
                {
                    "effective_from": [
                        _(
                            "A new reporting assignment must start after the "
                            "current assignment's effective date."
                        )
                    ]
                }
            )
        assignment = EmployeeReportingAssignment.objects.create(
            employee=locked,
            manager=manager,
            effective_from=effective_from,
            effective_to=_as_date(data.get("effective_to")),
            note=data.get("note") or "",
            created_by=actor,
        )
        if effective_from <= date.today() and assignment.effective_to is None:
            work_info = getattr(locked, "employee_work_info", None)
            if work_info is not None:
                work_info.reporting_manager_id = manager
                work_info.save()
    return assignment


# ---------------------------------------------------------------------------
# Feature F — lifecycle
# ---------------------------------------------------------------------------

LIFECYCLE_TRANSITIONS = {
    "draft": ("active", "probation", "terminated"),
    "active": ("probation", "on_leave", "notice", "resigned", "terminated"),
    "probation": ("active", "notice", "resigned", "terminated"),
    "on_leave": ("active", "notice", "resigned", "terminated"),
    "notice": ("resigned", "terminated", "active"),
    "resigned": ("active",),
    "terminated": ("active",),
}


def current_lifecycle(employee, on_date=None):
    on_date = on_date or date.today()
    return (
        EmployeeLifecycleStatus.objects.filter(
            employee=employee, effective_from__lte=on_date
        )
        .order_by("-effective_from", "-id")
        .first()
    )


def validate_lifecycle_transition(employee, status, effective_from=None):
    if status not in dict(LIFECYCLE_STATUS_CHOICES):
        raise ValidationError({"status": [_("Unknown lifecycle status.")]})
    current = current_lifecycle(employee)
    if current is None:
        if status not in ("draft", "active"):
            raise ValidationError(
                {"status": [_("The first status must be draft or active.")]}
            )
        return current
    if current.status == status:
        raise ValidationError({"status": [_("The employee is already in this state.")]})
    if status not in LIFECYCLE_TRANSITIONS.get(current.status, ()):
        raise ValidationError(
            {
                "status": [
                    _("Cannot change status from {old} to {new}.").format(
                        old=current.get_status_display(),
                        new=dict(LIFECYCLE_STATUS_CHOICES)[status],
                    )
                ]
            }
        )
    if effective_from is not None and effective_from <= current.effective_from:
        raise ValidationError(
            {
                "effective_from": [
                    _(
                        "A new status must take effect after the current "
                        "status's effective date."
                    )
                ]
            }
        )
    return current


def transition_lifecycle(employee, status, effective_from=None, reason="", actor=None):
    """Apply a lifecycle state, preserving every previous row."""
    with transaction.atomic():
        locked = Employee.objects.select_for_update().get(pk=employee.pk)
        effective_from = _as_date(effective_from or date.today())
        if effective_from > date.today():
            raise ValidationError(
                {"effective_from": [_("Future-dated effective dates are not supported yet.")]}
            )
        current = validate_lifecycle_transition(locked, status, effective_from)
        if current is not None:
            current.effective_to = effective_from - timedelta(days=1)
            current.save(update_fields=["effective_to"])
        row = EmployeeLifecycleStatus.objects.create(
            employee=locked,
            status=status,
            effective_from=effective_from,
            reason=reason or "",
            created_by=actor,
        )
        if effective_from <= date.today():
            latest = current_lifecycle(locked)
            if latest is not None and latest.pk == row.pk:
                locked.is_active = status in LOGIN_CAPABLE_STATUSES
                locked.save(update_fields=["is_active"])
                locked.sync_login_access()
    return row


def ensure_initial_lifecycle(employee, actor=None):
    """Give legacy employees a starting history row exactly once."""
    existing = EmployeeLifecycleStatus.objects.filter(employee=employee).first()
    if existing is not None:
        return existing
    status = "active" if getattr(employee, "is_active", False) else "draft"
    return EmployeeLifecycleStatus.objects.create(
        employee=employee,
        status=status,
        effective_from=date.today(),
        reason=_("Initial status"),
        created_by=actor,
    )


# ---------------------------------------------------------------------------
# Feature G — employee documents
# ---------------------------------------------------------------------------


def _sha256(file):
    import hashlib

    digest = hashlib.sha256()
    file.seek(0)
    for chunk in file.chunks():
        digest.update(chunk)
    file.seek(0)
    return digest.hexdigest()


def register_employee_document(
    employee,
    file,
    title,
    category="",
    sensitivity="internal",
    actor=None,
):
    """Validate and store an employee document with metadata."""
    from horilla_documents.models import Document

    from .validators import validate_employee_document_file

    if not title or len(title.strip()) < 3:
        raise ValidationError({"title": [_("Title must be at least 3 characters.")]})
    if sensitivity not in dict(DOCUMENT_SENSITIVITY_CHOICES):
        raise ValidationError({"sensitivity": [_("Unknown sensitivity level.")]})
    validate_employee_document_file(file)
    checksum = _sha256(file)
    content_type = getattr(file, "content_type", "") or ""
    size = getattr(file, "size", 0) or 0

    with transaction.atomic():
        locked = Employee.objects.select_for_update().get(pk=employee.pk)
        document = Document.objects.create(
            title=title.strip(),
            employee_id=locked,
            document=file,
            status="approved",
        )
        metadata = EmployeeDocumentMetadata.objects.create(
            document=document,
            employee=locked,
            category=category or "",
            sensitivity=sensitivity,
            checksum=checksum,
            file_size=size,
            content_type=content_type[:100],
            created_by=actor,
        )
    return metadata
