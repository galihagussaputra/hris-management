"""Explicit permission policy for Phase 3C employee models."""

from __future__ import annotations

EMPLOYEE_PERMISSION_ACTIONS = ("view", "add", "change", "delete")

EMPLOYEE_PERMISSION_MODELS = (
    "employeeidentity",
    "employeelifecyclestatus",
    "employeeorgassignment",
    "employeereportingassignment",
    "employeedocumentmetadata",
)

EMPLOYEE_PERMISSIONS = {
    model: tuple(f"{action}_{model}" for action in EMPLOYEE_PERMISSION_ACTIONS)
    for model in EMPLOYEE_PERMISSION_MODELS
}

EMPLOYEE_FULL_PERMISSIONS = {
    model: tuple(f"hris_employee.{codename}" for codename in codenames)
    for model, codenames in EMPLOYEE_PERMISSIONS.items()
}


def has_employee_permission(user, model, action):
    """Return whether ``user`` explicitly holds a first-party permission."""
    if model not in EMPLOYEE_PERMISSIONS:
        raise ValueError(f"Unknown employee model: {model}")
    if action not in EMPLOYEE_PERMISSION_ACTIONS:
        raise ValueError(f"Unknown employee permission action: {action}")
    if not getattr(user, "is_authenticated", False):
        return False
    return user.has_perm(f"hris_employee.{action}_{model}")
