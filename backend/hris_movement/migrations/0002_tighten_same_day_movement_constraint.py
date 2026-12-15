from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("hris_movement", "0001_initial"),
    ]

    operations = [
        migrations.RemoveConstraint(
            model_name="employeemovement",
            name="hris_movement_one_active_per_employee_effective_date",
        ),
        migrations.AddConstraint(
            model_name="employeemovement",
            constraint=models.UniqueConstraint(
                condition=models.Q(
                    (
                        "status__in",
                        [
                            "draft",
                            "submitted",
                            "pending_approval",
                            "approved",
                            "pending_activation",
                            "applied",
                            "failed",
                        ],
                    )
                ),
                fields=("employee", "effective_date"),
                name="hris_movement_one_active_per_employee_effective_date",
            ),
        ),
    ]
