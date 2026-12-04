"""Company-scoped REST endpoints for organization hierarchy nodes."""

from __future__ import annotations

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import Q
from django.utils.decorators import method_decorator
from django.utils.translation import gettext_lazy as _
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from horilla.horilla_middlewares import get_selected_company
from horilla_api.api_decorators.base.decorators import permission_required
from horilla_api.api_methods.base.pagination import HorillaPageNumberPagination

from .models import Grade, Group, JobLevel, JobTitle, PositionTitleMapping, Section
from .serializers import (
    GradeSerializer,
    GroupSerializer,
    JobLevelSerializer,
    JobTitleSerializer,
    PositionTitleMappingSerializer,
    SectionSerializer,
)


class OrganizationNodeAPIView(APIView):
    """Shared list/detail/create/update/archive behaviour for hierarchy nodes.

    Access is gated by the model's explicit codenames. Listing and detail
    queries are scoped to the selected company in addition to the manager-level
    tenancy guard, so an API caller can never widen scope with a query param.
    """

    permission_classes = [IsAuthenticated]
    model = None
    serializer_class = None
    permission_prefix = None
    search_fields = ("name", "code", "description")
    has_active = True
    filter_fields = ()
    filter_map = {}
    ordering_fields = ("name", "code", "created_at", "is_active")
    default_ordering = "name"

    # ------------------------------------------------------------------
    # Query helpers
    # ------------------------------------------------------------------

    def base_queryset(self):
        queryset = self.model.objects.get_queryset()
        request = self.request
        company = get_selected_company()

        if not company:
            if request.user.is_superuser:
                return queryset
            return queryset.none()

        if company == "all":
            if request.user.is_superuser:
                return queryset
            allowed = getattr(request, "all_my_company_ids", None)
            if allowed is None:
                allowed = getattr(request, "allowed_company_ids", None)
            if not allowed:
                return queryset.none()
            return queryset.filter(company_id__in=allowed)

        return queryset.filter(company_id=company)

    def list_queryset(self):
        queryset = self.base_queryset()

        if self.has_active:
            raw_active = self.request.query_params.get("is_active")
            if raw_active is None:
                queryset = queryset.filter(is_active=True)
            else:
                active = raw_active.strip().lower()
                if active in {"all", "any"}:
                    pass
                elif active in {"true", "1", "active"}:
                    queryset = queryset.filter(is_active=True)
                elif active in {"false", "0", "inactive"}:
                    queryset = queryset.filter(is_active=False)
                else:
                    raise DjangoValidationError(
                        {"is_active": _("Use true, false, or all.")}
                    )

        search = self.request.query_params.get("search", "").strip()
        if search:
            query = Q()
            for field in self.search_fields:
                query |= Q(**{f"{field}__icontains": search})
            queryset = queryset.filter(query)

        for field in self.filter_fields:
            value = self.request.query_params.get(field)
            if value in (None, ""):
                continue
            orm_field = self.filter_map.get(field, field)
            try:
                queryset = queryset.filter(**{orm_field: value})
            except (TypeError, ValueError, DjangoValidationError) as exc:
                raise DjangoValidationError(
                    {field: _("Invalid filter value.")}
                ) from exc

        ordering = self.request.query_params.get("ordering", self.default_ordering)
        field = ordering.lstrip("-")
        if field not in self.ordering_fields:
            field = self.default_ordering
            ordering = field
        prefix = "-" if ordering.startswith("-") else ""
        return queryset.order_by(f"{prefix}{field}")

    def detail_queryset(self):
        return self.base_queryset()

    def get_object(self, pk):
        return self.detail_queryset().filter(pk=pk).first()

    def serialize(self, instance):
        return self.serializer_class(
            instance, context={"request": self.request}
        ).data

    def validate_request(self, serializer):
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        return None

    # ------------------------------------------------------------------
    # HTTP methods
    # ------------------------------------------------------------------

    def get(self, request, pk=None):
        if pk is not None:
            instance = self.get_object(pk)
            if instance is None:
                return Response(
                    {"error": _("Organization record not found.")},
                    status=status.HTTP_404_NOT_FOUND,
                )
            return Response(self.serialize(instance), status=status.HTTP_200_OK)

        try:
            queryset = self.list_queryset()
        except DjangoValidationError as exc:
            return Response(
                exc.message_dict, status=status.HTTP_400_BAD_REQUEST
            )

        paginator = HorillaPageNumberPagination()
        page = paginator.paginate_queryset(queryset, request)
        serializer = self.serializer_class(
            page, many=True, context={"request": request}
        )
        return paginator.get_paginated_response(serializer.data)

    def post(self, request):
        serializer = self.serializer_class(
            data=request.data, context={"request": request}
        )
        error = self.validate_request(serializer)
        if error is not None:
            return error
        instance = serializer.save()
        return Response(self.serialize(instance), status=status.HTTP_201_CREATED)

    def put(self, request, pk):
        instance = self.get_object(pk)
        if instance is None:
            return Response(
                {"error": _("Organization record not found.")},
                status=status.HTTP_404_NOT_FOUND,
            )
        serializer = self.serializer_class(
            instance, data=request.data, context={"request": request}
        )
        error = self.validate_request(serializer)
        if error is not None:
            return error
        instance = serializer.save()
        return Response(self.serialize(instance), status=status.HTTP_200_OK)

    def patch(self, request, pk):
        instance = self.get_object(pk)
        if instance is None:
            return Response(
                {"error": _("Organization record not found.")},
                status=status.HTTP_404_NOT_FOUND,
            )
        serializer = self.serializer_class(
            instance,
            data=request.data,
            partial=True,
            context={"request": request},
        )
        error = self.validate_request(serializer)
        if error is not None:
            return error
        instance = serializer.save()
        return Response(self.serialize(instance), status=status.HTTP_200_OK)

    def delete(self, request, pk):
        instance = self.get_object(pk)
        if instance is None:
            return Response(
                {"error": _("Organization record not found.")},
                status=status.HTTP_404_NOT_FOUND,
            )
        if instance.is_active:
            instance.is_active = False
            instance.save(update_fields=["is_active"])
        return Response(self.serialize(instance), status=status.HTTP_200_OK)


class SectionView(OrganizationNodeAPIView):
    model = Section
    serializer_class = SectionSerializer
    permission_prefix = "section"
    search_fields = ("name", "code", "description", "department_id__department")
    filter_fields = ("department_id", "company_id")

    @method_decorator(permission_required("hris_organization.view_section"))
    def get(self, request, pk=None):
        return super().get(request, pk=pk)

    @method_decorator(permission_required("hris_organization.add_section"))
    def post(self, request):
        return super().post(request)

    @method_decorator(permission_required("hris_organization.change_section"))
    def put(self, request, pk):
        return super().put(request, pk=pk)

    @method_decorator(permission_required("hris_organization.change_section"))
    def patch(self, request, pk):
        return super().patch(request, pk=pk)

    @method_decorator(permission_required("hris_organization.delete_section"))
    def delete(self, request, pk):
        return super().delete(request, pk=pk)


class GroupView(OrganizationNodeAPIView):
    model = Group
    serializer_class = GroupSerializer
    permission_prefix = "group"
    search_fields = (
        "name",
        "code",
        "description",
        "section_id__name",
        "section_id__department_id__department",
    )
    filter_fields = ("section_id", "department_id", "company_id")

    @method_decorator(permission_required("hris_organization.view_group"))
    def get(self, request, pk=None):
        return super().get(request, pk=pk)

    @method_decorator(permission_required("hris_organization.add_group"))
    def post(self, request):
        return super().post(request)

    @method_decorator(permission_required("hris_organization.change_group"))
    def put(self, request, pk):
        return super().put(request, pk=pk)

    @method_decorator(permission_required("hris_organization.change_group"))
    def patch(self, request, pk):
        return super().patch(request, pk=pk)

    @method_decorator(permission_required("hris_organization.delete_group"))
    def delete(self, request, pk):
        return super().delete(request, pk=pk)


class JobTitleView(OrganizationNodeAPIView):
    model = JobTitle
    serializer_class = JobTitleSerializer
    permission_prefix = "jobtitle"
    search_fields = (
        "name",
        "code",
        "description",
        "group_id__name",
        "group_id__section_id__name",
        "group_id__section_id__department_id__department",
    )
    filter_fields = ("group_id", "section_id", "department_id", "company_id")
    filter_map = {
        "section_id": "group_id__section_id",
        "department_id": "group_id__section_id__department_id",
    }

    @method_decorator(permission_required("hris_organization.view_jobtitle"))
    def get(self, request, pk=None):
        return super().get(request, pk=pk)

    @method_decorator(permission_required("hris_organization.add_jobtitle"))
    def post(self, request):
        return super().post(request)

    @method_decorator(permission_required("hris_organization.change_jobtitle"))
    def put(self, request, pk):
        return super().put(request, pk=pk)

    @method_decorator(permission_required("hris_organization.change_jobtitle"))
    def patch(self, request, pk):
        return super().patch(request, pk=pk)

    @method_decorator(permission_required("hris_organization.delete_jobtitle"))
    def delete(self, request, pk):
        return super().delete(request, pk=pk)


class JobLevelView(OrganizationNodeAPIView):
    model = JobLevel
    serializer_class = JobLevelSerializer
    permission_prefix = "joblevel"
    search_fields = ("name", "code", "description")
    filter_fields = ("company_id",)

    @method_decorator(permission_required("hris_organization.view_joblevel"))
    def get(self, request, pk=None):
        return super().get(request, pk=pk)

    @method_decorator(permission_required("hris_organization.add_joblevel"))
    def post(self, request):
        return super().post(request)

    @method_decorator(permission_required("hris_organization.change_joblevel"))
    def put(self, request, pk):
        return super().put(request, pk=pk)

    @method_decorator(permission_required("hris_organization.change_joblevel"))
    def patch(self, request, pk):
        return super().patch(request, pk=pk)

    @method_decorator(permission_required("hris_organization.delete_joblevel"))
    def delete(self, request, pk):
        return super().delete(request, pk=pk)


class GradeView(OrganizationNodeAPIView):
    model = Grade
    serializer_class = GradeSerializer
    permission_prefix = "grade"
    search_fields = ("name", "code", "description")
    filter_fields = ("company_id",)

    @method_decorator(permission_required("hris_organization.view_grade"))
    def get(self, request, pk=None):
        return super().get(request, pk=pk)

    @method_decorator(permission_required("hris_organization.add_grade"))
    def post(self, request):
        return super().post(request)

    @method_decorator(permission_required("hris_organization.change_grade"))
    def put(self, request, pk):
        return super().put(request, pk=pk)

    @method_decorator(permission_required("hris_organization.change_grade"))
    def patch(self, request, pk):
        return super().patch(request, pk=pk)

    @method_decorator(permission_required("hris_organization.delete_grade"))
    def delete(self, request, pk):
        return super().delete(request, pk=pk)


class PositionTitleMappingView(OrganizationNodeAPIView):
    """Compatibility bridge: one Position may map to at most one JobTitle."""

    model = PositionTitleMapping
    serializer_class = PositionTitleMappingSerializer
    permission_prefix = "positiontitlemapping"
    has_active = False
    search_fields = (
        "job_position__job_position",
        "job_title__name",
        "job_title__group_id__name",
        "job_title__group_id__section_id__name",
        "job_title__group_id__section_id__department_id__department",
    )
    filter_fields = ("job_position", "job_title", "department_id", "company_id")
    filter_map = {
        "department_id": "job_position__department_id",
        "company_id": "job_title__company_id",
    }
    ordering_fields = ("mapped_at", "job_position__job_position", "job_title__name")
    default_ordering = "-mapped_at"

    def base_queryset(self):
        queryset = self.model.objects.select_related(
            "job_position",
            "job_position__department_id",
            "job_title",
            "job_title__group_id",
            "job_title__group_id__section_id",
            "job_title__group_id__section_id__department_id",
        )
        request = self.request
        company = get_selected_company()

        if not company:
            if request.user.is_superuser:
                return queryset
            return queryset.none()

        if company == "all":
            if request.user.is_superuser:
                return queryset
            allowed = getattr(request, "all_my_company_ids", None)
            if allowed is None:
                allowed = getattr(request, "allowed_company_ids", None)
            if not allowed:
                return queryset.none()
            return queryset.filter(job_title__company_id__in=allowed)

        return queryset.filter(job_title__company_id=company)

    @method_decorator(
        permission_required("hris_organization.view_positiontitlemapping")
    )
    def get(self, request, pk=None):
        return super().get(request, pk=pk)

    @method_decorator(
        permission_required("hris_organization.add_positiontitlemapping")
    )
    def post(self, request):
        return super().post(request)

    @method_decorator(
        permission_required("hris_organization.change_positiontitlemapping")
    )
    def put(self, request, pk):
        return super().put(request, pk=pk)

    @method_decorator(
        permission_required("hris_organization.change_positiontitlemapping")
    )
    def patch(self, request, pk):
        return super().patch(request, pk=pk)

    @method_decorator(
        permission_required("hris_organization.delete_positiontitlemapping")
    )
    def delete(self, request, pk):
        # The bridge has no is_active lifecycle; removing the mapping never
        # touches the upstream Position or the first-party JobTitle.
        instance = self.get_object(pk)
        if instance is None:
            return Response(
                {"error": _("Organization record not found.")},
                status=status.HTTP_404_NOT_FOUND,
            )
        instance.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
