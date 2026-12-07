"""Web routes for Employee Management screens."""

from django.urls import path

from . import cbv

urlpatterns = [
    path("employee-management/identities/", cbv.IdentityListView.as_view(), name="hris-employee-identity-view"),
    path("employee-management/identities/nav/", cbv.IdentityNavView.as_view(), name="hris-employee-identity-nav"),
    path("employee-management/identities/list/", cbv.IdentityList.as_view(), name="hris-employee-identity-list"),
    path("employee-management/lifecycle/", cbv.LifecycleListView.as_view(), name="hris-employee-lifecycle-view"),
    path("employee-management/lifecycle/nav/", cbv.LifecycleNavView.as_view(), name="hris-employee-lifecycle-nav"),
    path("employee-management/lifecycle/list/", cbv.LifecycleList.as_view(), name="hris-employee-lifecycle-list"),
    path("employee-management/lifecycle/create/", cbv.LifecycleFormView.as_view(), name="hris-employee-lifecycle-create"),
    path("employee-management/assignments/", cbv.OrgAssignmentListView.as_view(), name="hris-employee-assignment-view"),
    path("employee-management/assignments/nav/", cbv.OrgAssignmentNavView.as_view(), name="hris-employee-assignment-nav"),
    path("employee-management/assignments/list/", cbv.OrgAssignmentList.as_view(), name="hris-employee-assignment-list"),
    path("employee-management/assignments/create/", cbv.OrgAssignmentFormView.as_view(), name="hris-employee-assignment-create"),
    path("employee-management/reporting/", cbv.ReportingListView.as_view(), name="hris-employee-reporting-view"),
    path("employee-management/reporting/nav/", cbv.ReportingNavView.as_view(), name="hris-employee-reporting-nav"),
    path("employee-management/reporting/list/", cbv.ReportingList.as_view(), name="hris-employee-reporting-list"),
    path("employee-management/reporting/create/", cbv.ReportingFormView.as_view(), name="hris-employee-reporting-create"),
    path("employee-management/documents/", cbv.DocumentMetadataListView.as_view(), name="hris-employee-document-view"),
    path("employee-management/documents/nav/", cbv.DocumentMetadataNavView.as_view(), name="hris-employee-document-nav"),
    path("employee-management/documents/list/", cbv.DocumentMetadataList.as_view(), name="hris-employee-document-list"),
]
