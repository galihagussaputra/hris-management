"""Business services for Employee Management.

Services are the authoritative validation layer for both web and API. Feature A
exposes only the identity service; later features append their own services.
"""

from __future__ import annotations

from django.db import IntegrityError, transaction

from .models import EmployeeIdentity, build_employee_code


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
