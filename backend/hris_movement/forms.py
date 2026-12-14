from django import forms

from .models import EmployeeMovement


class EmployeeMovementForm(forms.ModelForm):
    class Meta:
        model = EmployeeMovement
        fields = [
            "employee",
            "movement_type",
            "effective_date",
            "reason",
            "note",
            "to_department",
            "to_section",
            "to_group",
            "to_job_position",
            "to_job_title",
            "to_job_level",
            "to_grade",
            "to_reporting_manager",
        ]
        widgets = {
            "effective_date": forms.DateInput(attrs={"type": "date"}),
            "reason": forms.Textarea(attrs={"rows": 2}),
            "note": forms.Textarea(attrs={"rows": 2}),
        }
