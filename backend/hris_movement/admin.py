from django.contrib import admin

from .models import EmployeeMovement, EmployeeMovementApproval


class EmployeeMovementApprovalInline(admin.TabularInline):
    model = EmployeeMovementApproval
    extra = 0


@admin.register(EmployeeMovement)
class EmployeeMovementAdmin(admin.ModelAdmin):
    list_display = ("id", "employee", "movement_type", "status", "effective_date", "requested_by", "approved_by", "applied_at")
    list_filter = ("status", "movement_type")
    search_fields = ("employee__employee_first_name", "employee__employee_last_name")
    inlines = [EmployeeMovementApprovalInline]
