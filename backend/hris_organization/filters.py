"""Filters for the organization structure management screens."""

from __future__ import annotations

import django_filters
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from base.models import Department
from horilla.filters import HorillaFilterSet

from .models import Group, Section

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
