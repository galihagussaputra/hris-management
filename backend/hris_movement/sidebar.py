from django.apps import apps
from django.urls import reverse_lazy
from django.utils.translation import gettext_lazy as _

from horilla.menu import settings_menu


def movement_access(request, submenu, user_perms, *args, **kwargs):
    return request.user.is_superuser or request.user.has_perm("hris_movement.view_employeemovement")


@settings_menu.register
class MovementSettings:
    title = _("Employee Movements")
    order = 4
    condition = lambda self, request: apps.is_installed("hris_movement")
    items = [
        {
            "label": _("Movements"),
            "url": reverse_lazy("hris-movement-view"),
            "accessibility": movement_access,
        }
    ]
