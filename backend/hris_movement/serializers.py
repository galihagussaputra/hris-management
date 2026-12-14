from rest_framework import serializers

from .models import EmployeeMovement, EmployeeMovementApproval


class EmployeeMovementApprovalSerializer(serializers.ModelSerializer):
    approver_name = serializers.CharField(source="approver.username", read_only=True)

    class Meta:
        model = EmployeeMovementApproval
        fields = ["id", "movement", "approver", "approver_name", "status", "comment", "decided_at", "created_at"]
        read_only_fields = fields


class EmployeeMovementSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source="employee.get_full_name", read_only=True)
    approvals = EmployeeMovementApprovalSerializer(many=True, read_only=True)

    class Meta:
        model = EmployeeMovement
        fields = [
            "id",
            "employee",
            "employee_name",
            "movement_type",
            "status",
            "reason",
            "note",
            "effective_date",
            "from_department",
            "from_section",
            "from_group",
            "from_job_position",
            "from_job_title",
            "from_job_level",
            "from_grade",
            "from_reporting_manager",
            "to_department",
            "to_section",
            "to_group",
            "to_job_position",
            "to_job_title",
            "to_job_level",
            "to_grade",
            "to_reporting_manager",
            "requested_by",
            "requested_at",
            "approved_by",
            "approved_at",
            "rejected_by",
            "rejected_at",
            "cancelled_by",
            "cancelled_at",
            "applied_at",
            "applied_org_assignment",
            "applied_reporting_assignment",
            "failure_reason",
            "created_at",
            "updated_at",
            "approvals",
        ]
        read_only_fields = [
            "status",
            "requested_by",
            "requested_at",
            "approved_by",
            "approved_at",
            "rejected_by",
            "rejected_at",
            "cancelled_by",
            "cancelled_at",
            "applied_at",
            "applied_org_assignment",
            "applied_reporting_assignment",
            "failure_reason",
            "created_at",
            "updated_at",
            "approvals",
            "from_department",
            "from_section",
            "from_group",
            "from_job_position",
            "from_job_title",
            "from_job_level",
            "from_grade",
            "from_reporting_manager",
        ]


class MovementActionSerializer(serializers.Serializer):
    comment = serializers.CharField(required=False, allow_blank=True, default="")
