"""Permission helpers for Employee Movement."""

from __future__ import annotations

from django.utils.translation import gettext_lazy as _


APP = "hris_movement"


def can_view(user):
    return user.is_superuser or user.has_perm(f"{APP}.view_employeemovement")


def can_manage(user):
    return user.is_superuser or user.has_perm(f"{APP}.change_employeemovement") or user.has_perm(f"{APP}.add_employeemovement")


def can_approve(user):
    return user.is_superuser or user.has_perm(f"{APP}.approve_employeemovement")


def require_view(user):
    if not can_view(user):
        from django.core.exceptions import PermissionDenied

        raise PermissionDenied(_("You do not have permission to view employee movements."))


def require_manage(user):
    if not can_manage(user):
        from django.core.exceptions import PermissionDenied

        raise PermissionDenied(_("You do not have permission to manage employee movements."))


def require_approve(user):
    if not can_approve(user):
        from django.core.exceptions import PermissionDenied

        raise PermissionDenied(_("You do not have permission to approve employee movements."))
