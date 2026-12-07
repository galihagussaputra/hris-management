"""Filters for Employee Management screens."""

from __future__ import annotations

import django_filters
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from horilla.filters import HorillaFilterSet

from .models import (
    EmployeeDocumentMetadata,
    EmployeeIdentity,
    EmployeeLifecycleStatus,
    EmployeeOrgAssignment,
    EmployeeReportingAssignment,
)


class IdentityFilter(HorillaFilterSet):
    search = django_filters.CharFilter(method="search_identity")

    class Meta:
        model = EmployeeIdentity
        fields = ["employee"]

    def search_identity(self, queryset, name, value):
        return queryset.filter(
            Q(employee_code__icontains=value)
            | Q(employee__employee_first_name__icontains=value)
            | Q(employee__employee_last_name__icontains=value)
            | Q(employee__email__icontains=value)
        )


class LifecycleFilter(HorillaFilterSet):
    search = django_filters.CharFilter(method="search_employee")

    class Meta:
        model = EmployeeLifecycleStatus
        fields = ["status", "employee"]

    def search_employee(self, queryset, name, value):
        return queryset.filter(
            Q(employee__employee_first_name__icontains=value)
            | Q(employee__employee_last_name__icontains=value)
            | Q(employee__email__icontains=value)
        )


class OrgAssignmentFilter(HorillaFilterSet):
    search = django_filters.CharFilter(method="search_employee")

    class Meta:
        model = EmployeeOrgAssignment
        fields = ["section", "group", "job_title", "job_level", "grade", "employee"]

    def search_employee(self, queryset, name, value):
        return queryset.filter(
            Q(employee__employee_first_name__icontains=value)
            | Q(employee__employee_last_name__icontains=value)
            | Q(employee__email__icontains=value)
        )


class ReportingFilter(HorillaFilterSet):
    search = django_filters.CharFilter(method="search_employee")

    class Meta:
        model = EmployeeReportingAssignment
        fields = ["employee", "manager"]

    def search_employee(self, queryset, name, value):
        return queryset.filter(
            Q(employee__employee_first_name__icontains=value)
            | Q(employee__employee_last_name__icontains=value)
            | Q(manager__employee_first_name__icontains=value)
            | Q(manager__employee_last_name__icontains=value)
        )


class DocumentMetadataFilter(HorillaFilterSet):
    search = django_filters.CharFilter(method="search_document")

    class Meta:
        model = EmployeeDocumentMetadata
        fields = ["sensitivity", "employee"]

    def search_document(self, queryset, name, value):
        return queryset.filter(
            Q(document__title__icontains=value)
            | Q(category__icontains=value)
            | Q(employee__employee_first_name__icontains=value)
            | Q(employee__employee_last_name__icontains=value)
        )
