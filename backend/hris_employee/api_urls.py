"""URLs for the first-party Employee Management API."""

from django.urls import path

from .api_views import (
    EmployeeDocumentDownloadAPIView,
    EmployeeDocumentListCreateAPIView,
    EmployeeEmploymentAPIView,
    EmployeeIdentityAPIView,
    EmployeeLifecycleAPIView,
    EmployeeOrgAssignmentAPIView,
    EmployeePersonalAPIView,
    EmployeeReportingAssignmentAPIView,
)

urlpatterns = [
    path(
        "employees/<int:pk>/identity/",
        EmployeeIdentityAPIView.as_view(),
        name="api-employee-management-identity",
    ),
    path(
        "employees/<int:pk>/personal/",
        EmployeePersonalAPIView.as_view(),
        name="api-employee-management-personal",
    ),
    path(
        "employees/<int:pk>/employment/",
        EmployeeEmploymentAPIView.as_view(),
        name="api-employee-management-employment",
    ),
    path(
        "employees/<int:pk>/organization-assignment/",
        EmployeeOrgAssignmentAPIView.as_view(),
        name="api-employee-management-organization-assignment",
    ),
    path(
        "employees/<int:pk>/reporting-manager/",
        EmployeeReportingAssignmentAPIView.as_view(),
        name="api-employee-management-reporting-manager",
    ),
    path(
        "employees/<int:pk>/lifecycle/",
        EmployeeLifecycleAPIView.as_view(),
        name="api-employee-management-lifecycle",
    ),
    path(
        "employees/<int:pk>/documents/",
        EmployeeDocumentListCreateAPIView.as_view(),
        name="api-employee-management-documents",
    ),
    path(
        "documents/<int:pk>/download/",
        EmployeeDocumentDownloadAPIView.as_view(),
        name="api-employee-management-document-download",
    ),
]
