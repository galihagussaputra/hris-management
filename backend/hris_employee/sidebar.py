"""Settings sidebar registration for Employee Management."""

from django.apps import apps
from django.urls import reverse_lazy
from django.utils.translation import gettext_lazy as _

from horilla.menu import settings_menu

from .permissions import has_employee_permission


def _can(request, model):
    return request.user.is_superuser or has_employee_permission(request.user, model, "view")


def identity_accessibility(request, submenu, user_perms, *args, **kwargs):
    return _can(request, "employeeidentity")


def lifecycle_accessibility(request, submenu, user_perms, *args, **kwargs):
    return _can(request, "employeelifecyclestatus")


def assignment_accessibility(request, submenu, user_perms, *args, **kwargs):
    return _can(request, "employeeorgassignment")


def reporting_accessibility(request, submenu, user_perms, *args, **kwargs):
    return _can(request, "employeereportingassignment")


def document_accessibility(request, submenu, user_perms, *args, **kwargs):
    return _can(request, "employeedocumentmetadata")


@settings_menu.register
class EmployeeManagementSettings:
    title = _("Employee Management")
    order = 3
    condition = lambda self, request: apps.is_installed("hris_employee")
    items = [
        {
            "label": _("Employee Identities"),
            "url": reverse_lazy("hris-employee-identity-view"),
            "accessibility": identity_accessibility,
        },
        {
            "label": _("Lifecycle Statuses"),
            "url": reverse_lazy("hris-employee-lifecycle-view"),
            "accessibility": lifecycle_accessibility,
        },
        {
            "label": _("Organizational Assignments"),
            "url": reverse_lazy("hris-employee-assignment-view"),
            "accessibility": assignment_accessibility,
        },
        {
            "label": _("Reporting Assignments"),
            "url": reverse_lazy("hris-employee-reporting-view"),
            "accessibility": reporting_accessibility,
        },
        {
            "label": _("Employee Documents"),
            "url": reverse_lazy("hris-employee-document-view"),
            "accessibility": document_accessibility,
        },
    ]
