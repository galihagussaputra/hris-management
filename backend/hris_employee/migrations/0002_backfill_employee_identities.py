"""Backfill immutable employee codes for pre-existing employees."""

from django.db import migrations


def backfill_identities(apps, schema_editor):
    Employee = apps.get_model("employee", "Employee")
    EmployeeIdentity = apps.get_model("hris_employee", "EmployeeIdentity")

    existing = set(
        EmployeeIdentity.objects.values_list("employee_id", flat=True)
    )
    to_create = [
        EmployeeIdentity(
            employee_id=employee_id,
            employee_code=f"EMP-{employee_id:06d}",
        )
        for employee_id in Employee.objects.values_list("id", flat=True)
        if employee_id not in existing
    ]
    EmployeeIdentity.objects.bulk_create(to_create, ignore_conflicts=True)


class Migration(migrations.Migration):
    dependencies = [
        ("employee", "0009_alter_actiontype_is_active_and_more"),
        ("hris_employee", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(backfill_identities, migrations.RunPython.noop),
    ]
