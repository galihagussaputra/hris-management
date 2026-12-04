"""DRF serializers for the organization structure API.

The serializers stay intentionally thin: all structural rules (parent scope,
company subset, required name, date ordering, uniqueness) live in the Phase 3A
services. Create and update call those services instead of saving models
directly, so the API cannot diverge from the admin/web paths.
"""

from __future__ import annotations

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError
from django.utils.translation import gettext_lazy as _
from rest_framework import serializers
from rest_framework.fields import get_error_detail

from base.models import Company, JobPosition
from horilla.horilla_middlewares import get_selected_company

from .models import Grade, Group, JobLevel, JobTitle, PositionTitleMapping, Section
from .services import (
    save_grade,
    save_group,
    save_job_level,
    save_job_title,
    save_position_title_mapping,
    save_section,
)


def _request_company_scope(request):
    """Companies the caller may write to in the current request.

    ``None`` means an unrestricted superuser context. An empty set means the
    request has no usable company scope and must not create or re-scope rows.
    The view still filters reads; this check closes the write path where a
    caller could otherwise post a company id that merely happens to be inside
    the parent node's scope.
    """
    selected = get_selected_company()
    user = request.user

    if selected in (None, ""):
        return None if user.is_superuser else set()
    if selected == "all":
        if user.is_superuser:
            return None
        allowed = getattr(request, "all_my_company_ids", None)
        if allowed is None:
            allowed = getattr(request, "allowed_company_ids", None)
        if allowed is None:
            from base.auth_backends import get_allowed_company_ids

            allowed = get_allowed_company_ids(user)
        return set(allowed or [])
    try:
        return {int(selected)}
    except (TypeError, ValueError):
        return set()


def _company_ids(validated_data, instance=None):
    """Pop company objects from validated data and return their primary keys."""
    companies = validated_data.pop("company_id", None)
    if companies is None:
        if instance is None:
            return []
        return list(instance.company_id.values_list("id", flat=True))
    return [company.pk for company in companies]


def _service_error(exc):
    """Convert a Django validation error into the API's normal 400 payload."""
    if isinstance(exc, DjangoValidationError):
        return serializers.ValidationError(get_error_detail(exc))
    if isinstance(exc, IntegrityError):
        return serializers.ValidationError(
            {"detail": "The record conflicts with an existing organization value."}
        )
    return exc


class OrganizationNodeSerializer(serializers.ModelSerializer):
    """Shared write path for hierarchy nodes backed by a Phase 3A service."""

    company_id = serializers.PrimaryKeyRelatedField(
        queryset=Company.objects.all(),
        many=True,
        required=True,
        allow_empty=False,
        error_messages={
            "empty": "At least one company scope is required.",
            "required": "At least one company scope is required.",
        },
    )
    company_names = serializers.CharField(read_only=True)

    save_service = None

    def validate_company_id(self, companies):
        scope = _request_company_scope(self.context["request"])
        requested = {company.pk for company in companies}
        if scope is not None and not requested.issubset(scope):
            raise serializers.ValidationError(
                _("Company scope must be within the selected company.")
            )
        return companies

    def create(self, validated_data):
        company_ids = _company_ids(validated_data)
        instance = self.Meta.model()
        for field, value in validated_data.items():
            setattr(instance, field, value)
        try:
            return self.save_service(
                instance,
                company_ids=company_ids,
                actor=self.context["request"].user,
            )
        except (DjangoValidationError, IntegrityError) as exc:
            raise _service_error(exc) from exc

    def update(self, instance, validated_data):
        company_ids = _company_ids(validated_data, instance=instance)
        for field, value in validated_data.items():
            setattr(instance, field, value)
        try:
            return self.save_service(
                instance,
                company_ids=company_ids,
                actor=self.context["request"].user,
            )
        except (DjangoValidationError, IntegrityError) as exc:
            raise _service_error(exc) from exc


class SectionSerializer(OrganizationNodeSerializer):
    department_name = serializers.CharField(
        source="department_id.department", read_only=True
    )
    save_service = staticmethod(save_section)

    class Meta:
        model = Section
        fields = (
            "id",
            "name",
            "code",
            "description",
            "department_id",
            "department_name",
            "company_id",
            "company_names",
            "effective_from",
            "effective_to",
            "is_active",
            "created_at",
            "created_by",
            "modified_by",
        )
        read_only_fields = ("id", "created_at", "created_by", "modified_by")


class GroupSerializer(OrganizationNodeSerializer):
    section_name = serializers.CharField(source="section_id.name", read_only=True)
    department_id = serializers.IntegerField(
        source="section_id.department_id_id", read_only=True
    )
    department_name = serializers.CharField(
        source="section_id.department_id.department", read_only=True
    )
    save_service = staticmethod(save_group)

    class Meta:
        model = Group
        fields = (
            "id",
            "name",
            "code",
            "description",
            "section_id",
            "section_name",
            "department_id",
            "department_name",
            "company_id",
            "company_names",
            "effective_from",
            "effective_to",
            "is_active",
            "created_at",
            "created_by",
            "modified_by",
        )
        read_only_fields = ("id", "created_at", "created_by", "modified_by")


class JobTitleSerializer(OrganizationNodeSerializer):
    group_name = serializers.CharField(source="group_id.name", read_only=True)
    section_id = serializers.IntegerField(
        source="group_id.section_id_id", read_only=True
    )
    section_name = serializers.CharField(
        source="group_id.section_id.name", read_only=True
    )
    department_id = serializers.IntegerField(
        source="group_id.section_id.department_id_id", read_only=True
    )
    department_name = serializers.CharField(
        source="group_id.section_id.department_id.department", read_only=True
    )
    save_service = staticmethod(save_job_title)

    class Meta:
        model = JobTitle
        fields = (
            "id",
            "name",
            "code",
            "description",
            "group_id",
            "group_name",
            "section_id",
            "section_name",
            "department_id",
            "department_name",
            "company_id",
            "company_names",
            "effective_from",
            "effective_to",
            "is_active",
            "created_at",
            "created_by",
            "modified_by",
        )
        read_only_fields = ("id", "created_at", "created_by", "modified_by")


class JobLevelSerializer(OrganizationNodeSerializer):
    save_service = staticmethod(save_job_level)

    class Meta:
        model = JobLevel
        fields = (
            "id",
            "name",
            "code",
            "description",
            "company_id",
            "company_names",
            "effective_from",
            "effective_to",
            "is_active",
            "created_at",
            "created_by",
            "modified_by",
        )
        read_only_fields = ("id", "created_at", "created_by", "modified_by")


class GradeSerializer(OrganizationNodeSerializer):
    save_service = staticmethod(save_grade)

    class Meta:
        model = Grade
        fields = (
            "id",
            "name",
            "code",
            "description",
            "company_id",
            "company_names",
            "effective_from",
            "effective_to",
            "is_active",
            "created_at",
            "created_by",
            "modified_by",
        )
        read_only_fields = ("id", "created_at", "created_by", "modified_by")


class PositionTitleMappingSerializer(serializers.ModelSerializer):
    job_position = serializers.PrimaryKeyRelatedField(
        queryset=JobPosition.objects.all()
    )
    job_position_name = serializers.CharField(
        source="job_position.job_position", read_only=True
    )
    department_id = serializers.IntegerField(
        source="job_position.department_id_id", read_only=True
    )
    department_name = serializers.CharField(
        source="job_position.department_id.department", read_only=True
    )
    job_title = serializers.PrimaryKeyRelatedField(queryset=JobTitle.objects.all())
    job_title_name = serializers.CharField(source="job_title.name", read_only=True)
    group_id = serializers.IntegerField(
        source="job_title.group_id_id", read_only=True
    )
    group_name = serializers.CharField(
        source="job_title.group_id.name", read_only=True
    )
    section_id = serializers.IntegerField(
        source="job_title.group_id.section_id_id", read_only=True
    )
    section_name = serializers.CharField(
        source="job_title.group_id.section_id.name", read_only=True
    )

    class Meta:
        model = PositionTitleMapping
        fields = (
            "id",
            "job_position",
            "job_position_name",
            "department_id",
            "department_name",
            "job_title",
            "job_title_name",
            "group_id",
            "group_name",
            "section_id",
            "section_name",
            "mapped_at",
            "mapped_by",
        )
        read_only_fields = ("id", "mapped_at", "mapped_by")

    def validate(self, attrs):
        title = attrs.get("job_title") or getattr(self.instance, "job_title", None)
        scope = _request_company_scope(self.context["request"])
        if title is not None and scope is not None:
            title_companies = set(title.company_id.values_list("id", flat=True))
            if not title_companies or not title_companies.issubset(scope):
                raise serializers.ValidationError(
                    {
                        "job_title": _(
                            "Job title company scope must be within the selected company."
                        )
                    }
                )
        return attrs

    def create(self, validated_data):
        mapping = PositionTitleMapping()
        for field, value in validated_data.items():
            setattr(mapping, field, value)
        try:
            return save_position_title_mapping(
                mapping, actor=self.context["request"].user
            )
        except (DjangoValidationError, IntegrityError) as exc:
            raise _service_error(exc) from exc

    def update(self, instance, validated_data):
        for field, value in validated_data.items():
            setattr(instance, field, value)
        try:
            return save_position_title_mapping(
                instance, actor=self.context["request"].user
            )
        except (DjangoValidationError, IntegrityError) as exc:
            raise _service_error(exc) from exc
