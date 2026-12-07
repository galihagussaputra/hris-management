"""DRF serializers for Employee Management."""

from __future__ import annotations

from rest_framework import serializers

from employee.models import Employee, EmployeeWorkInformation

from .models import (
    EmployeeDocumentMetadata,
    EmployeeIdentity,
    EmployeeLifecycleStatus,
    EmployeeOrgAssignment,
    EmployeeReportingAssignment,
)


class EmployeeIdentitySerializer(serializers.ModelSerializer):
    employee = serializers.IntegerField(source="employee_id", read_only=True)

    class Meta:
        model = EmployeeIdentity
        fields = ["employee", "employee_code", "created_at"]
        read_only_fields = fields


class EmployeeOrgAssignmentSerializer(serializers.ModelSerializer):
    employee = serializers.IntegerField(source="employee_id", read_only=True)

    class Meta:
        model = EmployeeOrgAssignment
        fields = [
            "id",
            "employee",
            "section",
            "group",
            "job_title",
            "job_level",
            "grade",
            "effective_from",
            "effective_to",
            "note",
            "created_at",
        ]
        read_only_fields = ["id", "employee", "created_at"]


class EmployeeReportingAssignmentSerializer(serializers.ModelSerializer):
    employee = serializers.IntegerField(source="employee_id", read_only=True)

    class Meta:
        model = EmployeeReportingAssignment
        fields = [
            "id",
            "employee",
            "manager",
            "effective_from",
            "effective_to",
            "note",
            "created_at",
        ]
        read_only_fields = ["id", "employee", "created_at"]


class EmployeeLifecycleStatusSerializer(serializers.ModelSerializer):
    employee = serializers.IntegerField(source="employee_id", read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = EmployeeLifecycleStatus
        fields = [
            "id",
            "employee",
            "status",
            "status_display",
            "effective_from",
            "effective_to",
            "reason",
            "created_at",
        ]
        read_only_fields = ["id", "employee", "status_display", "created_at"]


class EmployeeDocumentMetadataSerializer(serializers.ModelSerializer):
    employee = serializers.IntegerField(source="employee_id", read_only=True)
    document = serializers.IntegerField(source="document_id", read_only=True)
    title = serializers.CharField(source="document.title", read_only=True)
    download_url = serializers.SerializerMethodField()

    class Meta:
        model = EmployeeDocumentMetadata
        fields = [
            "id",
            "employee",
            "document",
            "title",
            "category",
            "sensitivity",
            "checksum",
            "file_size",
            "content_type",
            "download_url",
            "created_at",
        ]
        read_only_fields = fields

    def get_download_url(self, obj):
        request = self.context.get("request")
        if request is None:
            return None
        from django.urls import reverse

        return request.build_absolute_uri(
            reverse(
                "api-employee-management-document-download",
                kwargs={"pk": obj.pk},
            )
        )


class EmployeePersonalSerializer(serializers.ModelSerializer):
    class Meta:
        model = Employee
        fields = [
            "employee_profile",
            "phone",
            "address",
            "country",
            "state",
            "city",
            "zip",
            "dob",
            "gender",
            "qualification",
            "experience",
            "marital_status",
            "children",
            "emergency_contact",
            "emergency_contact_name",
            "emergency_contact_relation",
        ]


class EmployeeEmploymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmployeeWorkInformation
        fields = [
            "department_id",
            "job_position_id",
            "job_role_id",
            "shift_id",
            "work_type_id",
            "employee_type_id",
            "location",
            "email",
            "mobile",
            "date_joining",
            "contract_end_date",
            "basic_salary",
            "salary_hour",
        ]
