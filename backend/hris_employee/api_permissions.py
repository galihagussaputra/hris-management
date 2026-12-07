"""Shared API permission helpers for Employee Management."""

from __future__ import annotations


def get_request_employee(user):
    return getattr(user, "employee_get", None)


def can_view_employee(user, employee, permission: str) -> bool:
    """Owner, reporting manager, HR, or the matching first-party permission.

    This mirrors the upstream employee API object checks and adds an explicit
    first-party permission without widening what an ordinary employee sees.
    """
    if user is None or not getattr(user, "is_authenticated", False):
        return False
    if user.is_superuser or user.has_perm(permission):
        return True
    if user.has_perm("employee.view_employee"):
        return True

    actor = get_request_employee(user)
    if actor is None:
        return False
    if employee.pk == actor.pk:
        return True
    if employee.get_reporting_manager() == actor:
        return True
    return actor.get_subordinate_employees().filter(pk=employee.pk).exists()


def can_edit_employee(user, employee, permission: str) -> bool:
    if user is None or not getattr(user, "is_authenticated", False):
        return False
    if user.is_superuser or user.has_perm(permission):
        return True
    if user.has_perm("employee.change_employee"):
        return True

    actor = get_request_employee(user)
    if actor is None:
        return False
    if employee.pk == actor.pk:
        return True
    return employee.get_reporting_manager() == actor


RESTRICTED_SENSITIVITIES = ("confidential", "restricted")


def can_view_document(user, metadata, permission: str) -> bool:
    """Allow owners/HR, but require an explicit grant for sensitive files."""
    if not can_view_employee(user, metadata.employee, permission):
        return False
    if metadata.sensitivity not in RESTRICTED_SENSITIVITIES:
        return True
    if user.is_superuser or user.has_perm(permission):
        return True
    if user.has_perm("employee.view_employee"):
        return True
    actor = get_request_employee(user)
    return actor is not None and metadata.employee_id == actor.pk
