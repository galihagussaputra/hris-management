"""Admin registration for Employee Management."""

from django.contrib import admin

from .models import EmployeeIdentity


@admin.register(EmployeeIdentity)
class EmployeeIdentityAdmin(admin.ModelAdmin):
    list_display = ("employee", "employee_code", "created_at")
    search_fields = (
        "employee_code",
        "employee__employee_first_name",
        "employee__employee_last_name",
        "employee__email",
    )
    readonly_fields = ("employee", "employee_code", "created_at", "created_by")
