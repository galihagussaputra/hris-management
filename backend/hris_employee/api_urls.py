"""URLs for the first-party Employee Management API."""

from django.urls import path

from .api_views import EmployeeIdentityAPIView

urlpatterns = [
    path(
        "employees/<int:pk>/identity/",
        EmployeeIdentityAPIView.as_view(),
        name="api-employee-management-identity",
    ),
]
