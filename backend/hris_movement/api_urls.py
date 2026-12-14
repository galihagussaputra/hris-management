from django.urls import path

from . import api_views

urlpatterns = [
    path("movements/", api_views.EmployeeMovementListCreateAPIView.as_view(), name="api-employee-movement-list"),
    path("movements/<int:pk>/", api_views.EmployeeMovementDetailAPIView.as_view(), name="api-employee-movement-detail"),
    path("movements/<int:pk>/submit/", api_views.EmployeeMovementSubmitAPIView.as_view(), name="api-employee-movement-submit"),
    path("movements/<int:pk>/approve/", api_views.EmployeeMovementApproveAPIView.as_view(), name="api-employee-movement-approve"),
    path("movements/<int:pk>/reject/", api_views.EmployeeMovementRejectAPIView.as_view(), name="api-employee-movement-reject"),
    path("movements/<int:pk>/cancel/", api_views.EmployeeMovementCancelAPIView.as_view(), name="api-employee-movement-cancel"),
    path("movements/<int:pk>/apply/", api_views.EmployeeMovementApplyAPIView.as_view(), name="api-employee-movement-apply"),
    path("movements/apply-due/", api_views.EmployeeMovementApplyDueAPIView.as_view(), name="api-employee-movement-apply-due"),
]
