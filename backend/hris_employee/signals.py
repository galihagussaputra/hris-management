"""Signal wiring for Employee Management."""

from django.db.models.signals import post_save
from django.dispatch import receiver

from employee.models import Employee

from .services import ensure_employee_identity


@receiver(post_save, sender=Employee)
def create_employee_identity(sender, instance, raw=False, **kwargs):
    """Provision the immutable code right after an Employee is saved.

    ``raw`` is set while loading fixtures; those rows are backfilled by data
    migration instead of hitting the database mid-load.
    """
    if raw:
        return
    ensure_employee_identity(instance)
