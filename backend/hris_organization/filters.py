"""Filters for the organization structure management screens."""

from __future__ import annotations

import django_filters
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from base.models import Department, JobPosition
from horilla.filters import HorillaFilterSet

from .models import Grade, Group, JobLevel, JobTitle, PositionTitleMapping, Section

STATUS_CHOICES = (
    ("", _("All")),
    ("true", _("Active")),
    ("false", _("Archived")),
)


class OrganizationNodeFilter(HorillaFilterSet):
    """Shared search and status filtering for hierarchy nodes."""

    is_active = django_filters.ChoiceFilter(
        choices=STATUS_CHOICES,
        method="filter_status",
        label=_("Status"),
    )

    def filter_status(self, queryset, name, value):
        if value in (None, ""):
            return queryset
        return queryset.filter(is_active=value == "true")


class SectionViewFilter(OrganizationNodeFilter):
    search = django_filters.CharFilter(method="search_section")

    class Meta:
        model = Section
        fields = ["department_id", "company_id"]

    def search_section(self, queryset, name, value):
        return queryset.filter(
            Q(name__icontains=value)
            | Q(code__icontains=value)
            | Q(description__icontains=value)
            | Q(department_id__department__icontains=value)
        ).distinct()


class GroupViewFilter(OrganizationNodeFilter):
    search = django_filters.CharFilter(method="search_group")
    department_id = django_filters.ModelChoiceFilter(
        queryset=Department.objects.all(),
        field_name="section_id__department_id",
        label=_("Department"),
    )

    class Meta:
        model = Group
        fields = ["section_id", "company_id"]

    def search_group(self, queryset, name, value):
        return queryset.filter(
            Q(name__icontains=value)
            | Q(code__icontains=value)
            | Q(description__icontains=value)
            | Q(section_id__name__icontains=value)
            | Q(section_id__department_id__department__icontains=value)
        ).distinct()


class JobTitleViewFilter(OrganizationNodeFilter):
    search = django_filters.CharFilter(method="search_job_title")
    group_id = django_filters.ModelChoiceFilter(
        queryset=Group.objects.all(),
        label=_("Group"),
    )
    section_id = django_filters.ModelChoiceFilter(
        queryset=Section.objects.all(),
        field_name="group_id__section_id",
        label=_("Section"),
    )
    department_id = django_filters.ModelChoiceFilter(
        queryset=Department.objects.all(),
        field_name="group_id__section_id__department_id",
        label=_("Department"),
    )

    class Meta:
        model = JobTitle
        fields = ["company_id"]

    def search_job_title(self, queryset, name, value):
        return queryset.filter(
            Q(name__icontains=value)
            | Q(code__icontains=value)
            | Q(description__icontains=value)
            | Q(group_id__name__icontains=value)
            | Q(group_id__section_id__name__icontains=value)
            | Q(group_id__section_id__department_id__department__icontains=value)
        ).distinct()


class JobLevelViewFilter(OrganizationNodeFilter):
    search = django_filters.CharFilter(method="search_job_level")

    class Meta:
        model = JobLevel
        fields = ["company_id"]

    def search_job_level(self, queryset, name, value):
        return queryset.filter(
            Q(name__icontains=value)
            | Q(code__icontains=value)
            | Q(description__icontains=value)
        ).distinct()


class GradeViewFilter(OrganizationNodeFilter):
    search = django_filters.CharFilter(method="search_grade")

    class Meta:
        model = Grade
        fields = ["company_id"]

    def search_grade(self, queryset, name, value):
        return queryset.filter(
            Q(name__icontains=value)
            | Q(code__icontains=value)
            | Q(description__icontains=value)
        ).distinct()


class PositionTitleMappingViewFilter(HorillaFilterSet):
    search = django_filters.CharFilter(method="search_mapping")
    department_id = django_filters.ModelChoiceFilter(
        queryset=Department.objects.all(),
        field_name="job_position__department_id",
        label=_("Department"),
    )
    job_position = django_filters.ModelChoiceFilter(
        queryset=JobPosition.objects.all(),
        label=_("Job Position"),
    )
    job_title = django_filters.ModelChoiceFilter(
        queryset=JobTitle.objects.all(),
        label=_("Job Title"),
    )

    class Meta:
        model = PositionTitleMapping
        fields = ["job_position", "job_title"]

    def search_mapping(self, queryset, name, value):
        return queryset.filter(
            Q(job_position__job_position__icontains=value)
            | Q(job_title__name__icontains=value)
            | Q(job_title__code__icontains=value)
            | Q(job_title__group_id__name__icontains=value)
            | Q(job_title__group_id__section_id__name__icontains=value)
            | Q(job_title__group_id__section_id__department_id__department__icontains=value)
        ).distinct()
