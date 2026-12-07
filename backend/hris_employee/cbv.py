"""Generic class-based views for Employee Management screens."""

from __future__ import annotations

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.utils.decorators import method_decorator
from django.urls import reverse_lazy
from django.utils.translation import gettext_lazy as _

from horilla_views.generic.cbv.views import (
    HorillaFormView,
    HorillaListView,
    HorillaNavView,
    TemplateView,
)
from horilla.horilla_middlewares import _thread_locals

from .filters import (
    DocumentMetadataFilter,
    IdentityFilter,
    LifecycleFilter,
    OrgAssignmentFilter,
    ReportingFilter,
)
from .forms import (
    DocumentMetadataForm,
    LifecycleForm,
    OrgAssignmentForm,
    ReportingAssignmentForm,
)
from .models import (
    EmployeeDocumentMetadata,
    EmployeeIdentity,
    EmployeeLifecycleStatus,
    EmployeeOrgAssignment,
    EmployeeReportingAssignment,
)


class AddPermissionMixin:
    def dispatch(self, request, *args, **kwargs):
        if not request.user.has_perm(getattr(self, "add_perm", "")):
            return HttpResponse(status=403)
        return super().dispatch(request, *args, **kwargs)


# ---------------------------------------------------------------------------
# Identity (read-only list)
# ---------------------------------------------------------------------------


@method_decorator(login_required, name="dispatch")
class IdentityListView(TemplateView):
    template_name = "hris_employee/identity.html"

    def dispatch(self, request, *args, **kwargs):
        if not request.user.has_perm("hris_employee.view_employeeidentity"):
            return HttpResponse(status=403)
        return super().dispatch(request, *args, **kwargs)


@method_decorator(login_required, name="dispatch")
class IdentityNavView(HorillaNavView):
    nav_title = _("Employee Identities")
    search_swap_target = "#listContainer"
    filter_instance = IdentityFilter()
    filter_body_template = "hris_employee/identity_filter.html"

    def dispatch(self, request, *args, **kwargs):
        if not request.user.has_perm("hris_employee.view_employeeidentity"):
            return HttpResponse(status=403)
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        request = getattr(_thread_locals, "request", None)
        if request is not None:
            context["search_url"] = reverse_lazy("hris-employee-identity-list")
        return context


@method_decorator(login_required, name="dispatch")
class IdentityList(HorillaListView):
    model = EmployeeIdentity
    view_id = "hris-employee-identity-list"
    filter_class = IdentityFilter
    search_url = reverse_lazy("hris-employee-identity-list")
    columns = [
        (_("Employee"), "employee__get_full_name"),
        (_("Employee Code"), "employee_code"),
        (_("Created At"), "created_at"),
    ]
    header_attrs = {
        "employee_code": 'style="width:180px"',
        "created_at": 'style="width:160px"',
    }

    def dispatch(self, request, *args, **kwargs):
        if not request.user.has_perm("hris_employee.view_employeeidentity"):
            return HttpResponse(status=403)
        return super().dispatch(request, *args, **kwargs)


# ---------------------------------------------------------------------------
# Lifecycle
# ---------------------------------------------------------------------------


@method_decorator(login_required, name="dispatch")
class LifecycleListView(TemplateView):
    template_name = "hris_employee/lifecycle.html"

    def dispatch(self, request, *args, **kwargs):
        if not request.user.has_perm("hris_employee.view_employeelifecyclestatus"):
            return HttpResponse(status=403)
        return super().dispatch(request, *args, **kwargs)


@method_decorator(login_required, name="dispatch")
class LifecycleNavView(HorillaNavView):
    nav_title = _("Employee Lifecycle")
    search_swap_target = "#listContainer"
    filter_instance = LifecycleFilter()
    filter_body_template = "hris_employee/lifecycle_filter.html"
    create_attrs = "data-toggle='oh-modal-toggle' data-target='#genericModal' hx-target='#genericModalBody' hx-get='{url}'"
    create_attrs += ""

    def dispatch(self, request, *args, **kwargs):
        if not request.user.has_perm("hris_employee.view_employeelifecyclestatus"):
            return HttpResponse(status=403)
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        request = getattr(_thread_locals, "request", None)
        if request and request.user.has_perm("hris_employee.add_employeelifecyclestatus"):
            self.create_attrs = self.create_attrs.format(
                url=reverse_lazy("hris-employee-lifecycle-create")
            )
        else:
            self.create_attrs = None
        context = super().get_context_data(**kwargs)
        if request is not None:
            context["search_url"] = reverse_lazy("hris-employee-lifecycle-list")
        return context


@method_decorator(login_required, name="dispatch")
class LifecycleList(HorillaListView):
    model = EmployeeLifecycleStatus
    view_id = "hris-employee-lifecycle-list"
    filter_class = LifecycleFilter
    search_url = reverse_lazy("hris-employee-lifecycle-list")
    columns = [
        (_("Employee"), "employee__get_full_name"),
        (_("Status"), "get_status_display"),
        (_("Effective From"), "effective_from"),
        (_("Effective To"), "effective_to"),
        (_("Reason"), "reason"),
    ]

    def dispatch(self, request, *args, **kwargs):
        if not request.user.has_perm("hris_employee.view_employeelifecyclestatus"):
            return HttpResponse(status=403)
        return super().dispatch(request, *args, **kwargs)


@method_decorator(login_required, name="dispatch")
class LifecycleFormView(AddPermissionMixin, HorillaFormView):
    add_perm = "hris_employee.add_employeelifecyclestatus"
    model = EmployeeLifecycleStatus
    form_class = LifecycleForm
    new_display_title = _("Add Lifecycle Status")

    def form_valid(self, form):
        if form.is_valid():
            message = _("Lifecycle status recorded.")
            if form.instance.pk:
                messages.success(self.request, message)
                return self.HttpResponse()
        return super().form_valid(form)


# ---------------------------------------------------------------------------
# Organizational assignment
# ---------------------------------------------------------------------------


@method_decorator(login_required, name="dispatch")
class OrgAssignmentListView(TemplateView):
    template_name = "hris_employee/assignment.html"

    def dispatch(self, request, *args, **kwargs):
        if not request.user.has_perm("hris_employee.view_employeeorgassignment"):
            return HttpResponse(status=403)
        return super().dispatch(request, *args, **kwargs)


@method_decorator(login_required, name="dispatch")
class OrgAssignmentNavView(HorillaNavView):
    nav_title = _("Organizational Assignments")
    search_swap_target = "#listContainer"
    filter_instance = OrgAssignmentFilter()
    filter_body_template = "hris_employee/assignment_filter.html"
    create_attrs = "data-toggle='oh-modal-toggle' data-target='#genericModal' hx-target='#genericModalBody' hx-get='{url}'"

    def dispatch(self, request, *args, **kwargs):
        if not request.user.has_perm("hris_employee.view_employeeorgassignment"):
            return HttpResponse(status=403)
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        request = getattr(_thread_locals, "request", None)
        self.create_attrs = (
            "data-toggle='oh-modal-toggle' data-target='#genericModal' hx-target='#genericModalBody' hx-get='{url}'".format(
                url=reverse_lazy("hris-employee-assignment-create")
            )
            if request and request.user.has_perm("hris_employee.add_employeeorgassignment")
            else None
        )
        context = super().get_context_data(**kwargs)
        if request is not None:
            context["search_url"] = reverse_lazy("hris-employee-assignment-list")
        return context


@method_decorator(login_required, name="dispatch")
class OrgAssignmentList(HorillaListView):
    model = EmployeeOrgAssignment
    view_id = "hris-employee-assignment-list"
    filter_class = OrgAssignmentFilter
    search_url = reverse_lazy("hris-employee-assignment-list")
    columns = [
        (_("Employee"), "employee__get_full_name"),
        (_("Section"), "section"),
        (_("Group"), "group"),
        (_("Job Title"), "job_title"),
        (_("Job Level"), "job_level"),
        (_("Grade"), "grade"),
        (_("Effective From"), "effective_from"),
        (_("Effective To"), "effective_to"),
    ]

    def dispatch(self, request, *args, **kwargs):
        if not request.user.has_perm("hris_employee.view_employeeorgassignment"):
            return HttpResponse(status=403)
        return super().dispatch(request, *args, **kwargs)


@method_decorator(login_required, name="dispatch")
class OrgAssignmentFormView(AddPermissionMixin, HorillaFormView):
    add_perm = "hris_employee.add_employeeorgassignment"
    model = EmployeeOrgAssignment
    form_class = OrgAssignmentForm
    new_display_title = _("Add Organizational Assignment")

    def form_valid(self, form):
        if form.is_valid():
            if form.instance.pk:
                messages.success(self.request, _("Organizational assignment recorded."))
                return self.HttpResponse()
        return super().form_valid(form)


# ---------------------------------------------------------------------------
# Reporting
# ---------------------------------------------------------------------------


@method_decorator(login_required, name="dispatch")
class ReportingListView(TemplateView):
    template_name = "hris_employee/reporting.html"

    def dispatch(self, request, *args, **kwargs):
        if not request.user.has_perm("hris_employee.view_employeereportingassignment"):
            return HttpResponse(status=403)
        return super().dispatch(request, *args, **kwargs)


@method_decorator(login_required, name="dispatch")
class ReportingNavView(HorillaNavView):
    nav_title = _("Reporting Assignments")
    search_swap_target = "#listContainer"
    filter_instance = ReportingFilter()
    filter_body_template = "hris_employee/reporting_filter.html"
    create_attrs = "data-toggle='oh-modal-toggle' data-target='#genericModal' hx-target='#genericModalBody' hx-get='{url}'"

    def dispatch(self, request, *args, **kwargs):
        if not request.user.has_perm("hris_employee.view_employeereportingassignment"):
            return HttpResponse(status=403)
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        request = getattr(_thread_locals, "request", None)
        self.create_attrs = (
            "data-toggle='oh-modal-toggle' data-target='#genericModal' hx-target='#genericModalBody' hx-get='{url}'".format(
                url=reverse_lazy("hris-employee-reporting-create")
            )
            if request and request.user.has_perm("hris_employee.add_employeereportingassignment")
            else None
        )
        context = super().get_context_data(**kwargs)
        if request is not None:
            context["search_url"] = reverse_lazy("hris-employee-reporting-list")
        return context


@method_decorator(login_required, name="dispatch")
class ReportingList(HorillaListView):
    model = EmployeeReportingAssignment
    view_id = "hris-employee-reporting-list"
    filter_class = ReportingFilter
    search_url = reverse_lazy("hris-employee-reporting-list")
    columns = [
        (_("Employee"), "employee__get_full_name"),
        (_("Reporting Manager"), "manager__get_full_name"),
        (_("Effective From"), "effective_from"),
        (_("Effective To"), "effective_to"),
        (_("Note"), "note"),
    ]

    def dispatch(self, request, *args, **kwargs):
        if not request.user.has_perm("hris_employee.view_employeereportingassignment"):
            return HttpResponse(status=403)
        return super().dispatch(request, *args, **kwargs)


@method_decorator(login_required, name="dispatch")
class ReportingFormView(AddPermissionMixin, HorillaFormView):
    add_perm = "hris_employee.add_employeereportingassignment"
    model = EmployeeReportingAssignment
    form_class = ReportingAssignmentForm
    new_display_title = _("Add Reporting Assignment")

    def form_valid(self, form):
        if form.is_valid():
            if form.instance.pk:
                messages.success(self.request, _("Reporting assignment recorded."))
                return self.HttpResponse()
        return super().form_valid(form)


# ---------------------------------------------------------------------------
# Document metadata
# ---------------------------------------------------------------------------


@method_decorator(login_required, name="dispatch")
class DocumentMetadataListView(TemplateView):
    template_name = "hris_employee/document.html"

    def dispatch(self, request, *args, **kwargs):
        if not request.user.has_perm("hris_employee.view_employeedocumentmetadata"):
            return HttpResponse(status=403)
        return super().dispatch(request, *args, **kwargs)


@method_decorator(login_required, name="dispatch")
class DocumentMetadataNavView(HorillaNavView):
    nav_title = _("Employee Documents")
    search_swap_target = "#listContainer"
    filter_instance = DocumentMetadataFilter()
    filter_body_template = "hris_employee/document_filter.html"

    def dispatch(self, request, *args, **kwargs):
        if not request.user.has_perm("hris_employee.view_employeedocumentmetadata"):
            return HttpResponse(status=403)
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        request = getattr(_thread_locals, "request", None)
        if request is not None:
            context["search_url"] = reverse_lazy("hris-employee-document-list")
        return context


@method_decorator(login_required, name="dispatch")
class DocumentMetadataList(HorillaListView):
    model = EmployeeDocumentMetadata
    view_id = "hris-employee-document-list"
    filter_class = DocumentMetadataFilter
    search_url = reverse_lazy("hris-employee-document-list")
    columns = [
        (_("Employee"), "employee__get_full_name"),
        (_("Title"), "document__title"),
        (_("Category"), "category"),
        (_("Sensitivity"), "get_sensitivity_display"),
        (_("Size"), "file_size"),
        (_("Created At"), "created_at"),
    ]

    def dispatch(self, request, *args, **kwargs):
        if not request.user.has_perm("hris_employee.view_employeedocumentmetadata"):
            return HttpResponse(status=403)
        return super().dispatch(request, *args, **kwargs)
