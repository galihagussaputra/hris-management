"""DRF serializers for Employee Management."""

from __future__ import annotations

from rest_framework import serializers

from .models import EmployeeIdentity


class EmployeeIdentitySerializer(serializers.ModelSerializer):
    employee = serializers.IntegerField(source="employee_id", read_only=True)

    class Meta:
        model = EmployeeIdentity
        fields = ["employee", "employee_code", "created_at"]
        read_only_fields = fields
