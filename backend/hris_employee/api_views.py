"""Company-scoped REST endpoints for Employee Management."""

from __future__ import annotations

from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from django.utils.translation import gettext_lazy as _

from employee.models import Employee

from .api_permissions import can_view_employee
from .serializers import EmployeeIdentitySerializer
from .services import ensure_employee_identity


class EmployeeIdentityAPIView(APIView):
    """Read the immutable employee code for one employee."""

    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        employee = get_object_or_404(Employee.objects.all(), pk=pk)
        if not can_view_employee(
            request.user, employee, "hris_employee.view_employeeidentity"
        ):
            return Response(
                {"error": _("Permission denied")},
                status=status.HTTP_403_FORBIDDEN,
            )
        identity = ensure_employee_identity(employee)
        return Response(EmployeeIdentitySerializer(identity).data)
