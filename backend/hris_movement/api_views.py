from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from horilla_api.api_methods.base.methods import permission_based_queryset


def is_horilla_admin(user):
    return getattr(user, 'is_superuser', False) or getattr(user, 'is_staff', False)

from .models import EmployeeMovement
from .serializers import EmployeeMovementSerializer, MovementActionSerializer
from .services import (
    apply_due_movements,
    apply_movement,
    approve_movement,
    cancel_movement,
    create_movement,
    reject_movement,
    submit_movement,
    update_draft_movement,
)


def _as_400(exc):
    if hasattr(exc, "message_dict"):
        return Response(exc.message_dict, status=status.HTTP_400_BAD_REQUEST)
    return Response({"detail": list(getattr(exc, "messages", [str(exc)]))}, status=status.HTTP_400_BAD_REQUEST)


def _scope(user):
    qs = EmployeeMovement.objects.select_related(
        "employee", "to_department", "to_section", "to_group", "to_job_position", "to_job_title", "to_job_level", "to_grade", "to_reporting_manager"
    ).prefetch_related("approvals")
    if user.is_superuser or user.has_perm("hris_movement.view_employeemovement"):
        return qs
    # Non-admins: restrict to own record (safe default). Company scoping is enforced by manager on direct lookups.
    employee = getattr(user, "employee_get", None)
    if employee is None:
        return qs.none()
    return qs.filter(employee=employee)


def _can_manage(user):
    return is_horilla_admin(user) or user.has_perm("hris_movement.change_employeemovement") or user.has_perm("hris_movement.add_employeemovement")


def _can_approve(user):
    return is_horilla_admin(user) or user.has_perm("hris_movement.approve_employeemovement")


class EmployeeMovementListCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = _scope(request.user)
        employee_id = request.query_params.get("employee")
        if employee_id:
            qs = qs.filter(employee_id=employee_id)
        return Response(EmployeeMovementSerializer(qs, many=True).data)

    def post(self, request):
        if not _can_manage(request.user):
            return Response({"detail": "Permission denied."}, status=status.HTTP_403_FORBIDDEN)
        serializer = EmployeeMovementSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            movement = create_movement(actor=request.user, **serializer.validated_data)
        except DjangoValidationError as exc:
            return _as_400(exc)
        return Response(EmployeeMovementSerializer(movement).data, status=status.HTTP_201_CREATED)


class EmployeeMovementDetailAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        movement = _scope(request.user).filter(pk=pk).first()
        if movement is None:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(EmployeeMovementSerializer(movement).data)

    def patch(self, request, pk):
        if not _can_manage(request.user):
            return Response({"detail": "Permission denied."}, status=status.HTTP_403_FORBIDDEN)
        movement = _scope(request.user).filter(pk=pk).first()
        if movement is None:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        serializer = EmployeeMovementSerializer(movement, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        try:
            movement = update_draft_movement(movement, actor=request.user, **serializer.validated_data)
        except DjangoValidationError as exc:
            return _as_400(exc)
        return Response(EmployeeMovementSerializer(movement).data)


class _ActionBase(APIView):
    permission_classes = [IsAuthenticated]
    # Named ``movement_action`` rather than ``action``: drf-yasg treats a view
    # with an ``action`` attribute as a viewset and expects ``action_map``.
    movement_action = None

    def post(self, request, pk):
        movement = _scope(request.user).filter(pk=pk).first()
        if movement is None:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        serializer = MovementActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        comment = serializer.validated_data.get("comment", "")
        try:
            if self.movement_action == "submit":
                if not _can_manage(request.user):
                    return Response({"detail": "Permission denied."}, status=status.HTTP_403_FORBIDDEN)
                movement = submit_movement(movement, actor=request.user)
            elif self.movement_action == "approve":
                if not _can_approve(request.user):
                    return Response({"detail": "Permission denied."}, status=status.HTTP_403_FORBIDDEN)
                movement = approve_movement(movement, actor=request.user, comment=comment)
            elif self.movement_action == "reject":
                if not _can_approve(request.user):
                    return Response({"detail": "Permission denied."}, status=status.HTTP_403_FORBIDDEN)
                movement = reject_movement(movement, actor=request.user, comment=comment)
            elif self.movement_action == "cancel":
                if not _can_manage(request.user):
                    return Response({"detail": "Permission denied."}, status=status.HTTP_403_FORBIDDEN)
                movement = cancel_movement(movement, actor=request.user, comment=comment)
            elif self.movement_action == "apply":
                if not _can_approve(request.user) and not _can_manage(request.user):
                    return Response({"detail": "Permission denied."}, status=status.HTTP_403_FORBIDDEN)
                movement = apply_movement(movement, actor=request.user)
        except DjangoValidationError as exc:
            return _as_400(exc)
        return Response(EmployeeMovementSerializer(movement).data)


class EmployeeMovementSubmitAPIView(_ActionBase):
    movement_action = "submit"


class EmployeeMovementApproveAPIView(_ActionBase):
    movement_action = "approve"


class EmployeeMovementRejectAPIView(_ActionBase):
    movement_action = "reject"


class EmployeeMovementCancelAPIView(_ActionBase):
    movement_action = "cancel"


class EmployeeMovementApplyAPIView(_ActionBase):
    movement_action = "apply"


class EmployeeMovementApplyDueAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        if not (_can_manage(request.user) or _can_approve(request.user)):
            return Response({"detail": "Permission denied."}, status=status.HTTP_403_FORBIDDEN)
        result = apply_due_movements(actor=request.user)
        return Response(result)
