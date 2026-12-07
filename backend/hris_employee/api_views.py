"""Company-scoped REST endpoints for Employee Management."""

from __future__ import annotations

from django.core.exceptions import ValidationError as DjangoValidationError
from django.shortcuts import get_object_or_404
from django.utils.translation import gettext_lazy as _
from rest_framework import status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from employee.models import Employee

from .api_permissions import can_edit_employee, can_view_document, can_view_employee
from .models import (
    EmployeeDocumentMetadata,
    EmployeeLifecycleStatus,
    EmployeeOrgAssignment,
    EmployeeReportingAssignment,
)
from .serializers import (
    EmployeeDocumentMetadataSerializer,
    EmployeeEmploymentSerializer,
    EmployeeIdentitySerializer,
    EmployeeLifecycleStatusSerializer,
    EmployeeOrgAssignmentSerializer,
    EmployeePersonalSerializer,
    EmployeeReportingAssignmentSerializer,
)
from .services import (
    ensure_employee_identity,
    register_employee_document,
    save_org_assignment,
    save_reporting_assignment,
    transition_lifecycle,
    update_employee_employment,
    update_employee_personal,
)


def _validation_response(exc):
    detail = getattr(exc, "message_dict", None)
    if detail is None:
        detail = {"non_field_errors": list(getattr(exc, "messages", [str(exc)]))}
    return Response(detail, status=status.HTTP_400_BAD_REQUEST)


def _employee_or_403(request, pk, permission, edit=False):
    employee = get_object_or_404(Employee.objects.all(), pk=pk)
    checker = can_edit_employee if edit else can_view_employee
    if not checker(request.user, employee, permission):
        return None, Response(
            {"error": _("Permission denied")}, status=status.HTTP_403_FORBIDDEN
        )
    return employee, None


class EmployeeIdentityAPIView(APIView):
    """Read the immutable employee code for one employee."""

    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        employee, error = _employee_or_403(
            request, pk, "hris_employee.view_employeeidentity"
        )
        if error:
            return error
        identity = ensure_employee_identity(employee)
        return Response(EmployeeIdentitySerializer(identity).data)


class EmployeePersonalAPIView(APIView):
    """Read/update personal and emergency-contact data."""

    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser, FormParser, MultiPartParser]

    def get(self, request, pk):
        employee, error = _employee_or_403(request, pk, "employee.view_employee")
        if error:
            return error
        return Response(EmployeePersonalSerializer(employee).data)

    def patch(self, request, pk):
        employee, error = _employee_or_403(
            request, pk, "employee.change_employee", edit=True
        )
        if error:
            return error
        serializer = EmployeePersonalSerializer(employee, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        try:
            employee = update_employee_personal(
                employee, serializer.validated_data, actor=request.user
            )
        except DjangoValidationError as exc:
            return _validation_response(exc)
        return Response(EmployeePersonalSerializer(employee).data)


class EmployeeEmploymentAPIView(APIView):
    """Read/update employment/work information."""

    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        employee, error = _employee_or_403(request, pk, "employee.view_employee")
        if error:
            return error
        work_info = getattr(employee, "employee_work_info", None)
        if work_info is None:
            return Response(
                {"error": _("Work information not found.")},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(EmployeeEmploymentSerializer(work_info).data)

    def patch(self, request, pk):
        employee, error = _employee_or_403(
            request, pk, "employee.change_employee", edit=True
        )
        if error:
            return error
        work_info = getattr(employee, "employee_work_info", None)
        serializer = EmployeeEmploymentSerializer(
            work_info, data=request.data, partial=True
        )
        serializer.is_valid(raise_exception=True)
        try:
            work_info = update_employee_employment(
                employee, serializer.validated_data, actor=request.user
            )
        except DjangoValidationError as exc:
            return _validation_response(exc)
        return Response(EmployeeEmploymentSerializer(work_info).data)


class EmployeeOrgAssignmentAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        employee, error = _employee_or_403(
            request, pk, "hris_employee.view_employeeorgassignment"
        )
        if error:
            return error
        rows = EmployeeOrgAssignment.objects.filter(employee=employee)
        return Response(EmployeeOrgAssignmentSerializer(rows, many=True).data)

    def post(self, request, pk):
        employee, error = _employee_or_403(
            request, pk, "hris_employee.add_employeeorgassignment", edit=True
        )
        if error:
            return error
        serializer = EmployeeOrgAssignmentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            row = save_org_assignment(
                employee, serializer.validated_data, actor=request.user
            )
        except DjangoValidationError as exc:
            return _validation_response(exc)
        return Response(
            EmployeeOrgAssignmentSerializer(row).data, status=status.HTTP_201_CREATED
        )


class EmployeeReportingAssignmentAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        employee, error = _employee_or_403(
            request, pk, "hris_employee.view_employeereportingassignment"
        )
        if error:
            return error
        rows = EmployeeReportingAssignment.objects.filter(employee=employee)
        return Response(EmployeeReportingAssignmentSerializer(rows, many=True).data)

    def post(self, request, pk):
        employee, error = _employee_or_403(
            request, pk, "hris_employee.add_employeereportingassignment", edit=True
        )
        if error:
            return error
        serializer = EmployeeReportingAssignmentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            row = save_reporting_assignment(
                employee,
                serializer.validated_data.get("manager"),
                serializer.validated_data,
                actor=request.user,
            )
        except DjangoValidationError as exc:
            return _validation_response(exc)
        return Response(
            EmployeeReportingAssignmentSerializer(row).data,
            status=status.HTTP_201_CREATED,
        )


class EmployeeLifecycleAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        employee, error = _employee_or_403(
            request, pk, "hris_employee.view_employeelifecyclestatus"
        )
        if error:
            return error
        rows = EmployeeLifecycleStatus.objects.filter(employee=employee)
        return Response(EmployeeLifecycleStatusSerializer(rows, many=True).data)

    def post(self, request, pk):
        employee, error = _employee_or_403(
            request, pk, "hris_employee.add_employeelifecyclestatus", edit=True
        )
        if error:
            return error
        serializer = EmployeeLifecycleStatusSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            row = transition_lifecycle(
                employee,
                serializer.validated_data["status"],
                effective_from=serializer.validated_data.get("effective_from"),
                reason=serializer.validated_data.get("reason", ""),
                actor=request.user,
            )
        except DjangoValidationError as exc:
            return _validation_response(exc)
        return Response(
            EmployeeLifecycleStatusSerializer(row).data,
            status=status.HTTP_201_CREATED,
        )


class EmployeeDocumentListCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser, FormParser, MultiPartParser]

    def get(self, request, pk):
        employee, error = _employee_or_403(
            request, pk, "hris_employee.view_employeedocumentmetadata"
        )
        if error:
            return error
        rows = EmployeeDocumentMetadata.objects.filter(employee=employee).select_related(
            "document"
        )
        # filter out sensitive docs the actor cannot see
        visible = [
            row
            for row in rows
            if can_view_document(
                request.user, row, "hris_employee.view_employeedocumentmetadata"
            )
        ]
        return Response(
            EmployeeDocumentMetadataSerializer(
                visible, many=True, context={"request": request}
            ).data
        )

    def post(self, request, pk):
        employee, error = _employee_or_403(
            request, pk, "hris_employee.add_employeedocumentmetadata", edit=True
        )
        if error:
            return error
        file = request.FILES.get("document") or request.FILES.get("file")
        try:
            metadata = register_employee_document(
                employee,
                file,
                title=request.data.get("title", ""),
                category=request.data.get("category", ""),
                sensitivity=request.data.get("sensitivity", "internal"),
                actor=request.user,
            )
        except DjangoValidationError as exc:
            return _validation_response(exc)
        return Response(
            EmployeeDocumentMetadataSerializer(metadata, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )


class EmployeeDocumentDownloadAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        metadata = get_object_or_404(
            EmployeeDocumentMetadata.objects.select_related("document", "employee"), pk=pk
        )
        if not can_view_document(
            request.user, metadata, "hris_employee.view_employeedocumentmetadata"
        ):
            return Response(
                {"error": _("Permission denied")}, status=status.HTTP_403_FORBIDDEN
            )
        doc = metadata.document
        if not doc.document:
            return Response(
                {"error": _("Document file not found.")},
                status=status.HTTP_404_NOT_FOUND,
            )
        from django.http import FileResponse

        try:
            handle = doc.document.open("rb")
        except Exception:
            return Response(
                {"error": _("Document file not found.")},
                status=status.HTTP_404_NOT_FOUND,
            )
        response = FileResponse(handle, as_attachment=False)
        response["X-Content-Type-Options"] = "nosniff"
        return response
