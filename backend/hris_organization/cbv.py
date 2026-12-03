"""CBV screens for the first-party organization structure settings."""

from __future__ import annotations

from typing import Any

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import HttpResponse
from django.urls import reverse
from django.utils.decorators import method_decorator
from django.utils.translation import gettext_lazy as _

from horilla_views.cbv_methods import (
    AddOrChangePermissionMixin,
    login_required,
    permission_required,
)
from horilla_views.generic.cbv.views import (
    HorillaDetailedView,
    HorillaFormView,
    HorillaListView,
    HorillaNavView,
)

from .filters import GroupViewFilter, JobTitleViewFilter, SectionViewFilter
from .forms import GroupForm, JobTitleForm, SectionForm
from .models import Group, JobTitle, Section


def _add_service_errors(form, exc: ValidationError):
    """Surface service-layer validation on the same form fields."""
    if hasattr(exc, "message_dict"):
        for field, errors in exc.message_dict.items():
            for error in errors:
                if field in form.fields:
                    form.add_error(field, error)
                else:
                    form.add_error(None, error)
    else:
        for error in exc.messages:
            form.add_error(None, error)


class OrganizationListView(HorillaListView):
    """Shared list behaviour: company-scoped, status filterable, paged."""

    show_toggle_form = False
    header_attrs = {"action": """ style="width:150px !important" """}
    row_attrs = """
        hx-get='{detail_view}?instance_ids={ordered_ids}'
        hx-target="#genericModalBody"
        data-target="#genericModal"
        data-toggle="oh-modal-toggle"
        onclick="event.stopPropagation()"
    """

    def get_queryset(self, queryset=None, filtered=False, *args, **kwargs):
        # HorillaCompanyManager.all() hides archived rows via the request's
        # is_active parameter. Use its company-filtered queryset directly so
        # the explicit Status filter owns active/archived visibility while the
        # tenant scope still comes from CompanyMiddleware.
        if queryset is None and self.queryset is None:
            queryset = self.model.objects.get_queryset()
        return super().get_queryset(
            queryset=queryset, filtered=filtered, *args, **kwargs
        )


@method_decorator(login_required, name="dispatch")
@method_decorator(
    permission_required(perm="hris_organization.view_section"), name="dispatch"
)
class SectionListView(OrganizationListView):
    model = Section
    filter_class = SectionViewFilter
    columns = [
        (_("Section"), "name"),
        (_("Code"), "code"),
        (_("Department"), "department_id"),
        (_("Company"), "company_names"),
        (_("Status"), "status"),
    ]
    sortby_mapping = [
        (_("Section"), "name"),
        (_("Code"), "code"),
        (_("Department"), "department_id__department"),
    ]

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.search_url = reverse("organization-section-list")
        if self.request.user.has_perm("hris_organization.change_section"):
            self.action_method = "actions"


@method_decorator(login_required, name="dispatch")
@method_decorator(
    permission_required(perm="hris_organization.view_group"), name="dispatch"
)
class GroupListView(OrganizationListView):
    model = Group
    filter_class = GroupViewFilter
    columns = [
        (_("Group"), "name"),
        (_("Code"), "code"),
        (_("Section"), "section_id"),
        (_("Department"), "section_department"),
        (_("Company"), "company_names"),
        (_("Status"), "status"),
    ]
    sortby_mapping = [
        (_("Group"), "name"),
        (_("Code"), "code"),
        (_("Section"), "section_id__name"),
    ]

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.search_url = reverse("organization-group-list")
        if self.request.user.has_perm("hris_organization.change_group"):
            self.action_method = "actions"


@method_decorator(login_required, name="dispatch")
@method_decorator(
    permission_required(perm="hris_organization.view_section"), name="dispatch"
)
class SectionNavView(HorillaNavView):
    nav_title = _("Sections")
    filter_instance = SectionViewFilter()
    filter_body_template = "hris_organization/section_filter.html"
    template_name = "generic/inline_nav.html"
    search_swap_target = "#listContainer"

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.search_url = reverse("organization-section-list")
        if self.request.user.has_perm("hris_organization.add_section"):
            self.create_attrs = f"""
                onclick="event.stopPropagation();"
                hx-get="{reverse('organization-section-create')}"
                hx-target="#genericModalBody"
                data-toggle="oh-modal-toggle"
                data-target="#genericModal"
            """


@method_decorator(login_required, name="dispatch")
@method_decorator(
    permission_required(perm="hris_organization.view_group"), name="dispatch"
)
class GroupNavView(HorillaNavView):
    nav_title = _("Groups")
    filter_instance = GroupViewFilter()
    filter_body_template = "hris_organization/group_filter.html"
    template_name = "generic/inline_nav.html"
    search_swap_target = "#listContainer"

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.search_url = reverse("organization-group-list")
        if self.request.user.has_perm("hris_organization.add_group"):
            self.create_attrs = f"""
                onclick="event.stopPropagation();"
                hx-get="{reverse('organization-group-create')}"
                hx-target="#genericModalBody"
                data-toggle="oh-modal-toggle"
                data-target="#genericModal"
            """


@method_decorator(login_required, name="dispatch")
@method_decorator(
    permission_required(perm="hris_organization.view_section"), name="dispatch"
)
class SectionDetailView(HorillaDetailedView):
    model = Section
    title = _("Section Details")
    header = {}
    body = [
        (_("Name"), "name"),
        (_("Code"), "code"),
        (_("Department"), "department_id"),
        (_("Company"), "company_names"),
        (_("Status"), "status"),
        (_("Effective From"), "effective_from"),
        (_("Effective To"), "effective_to"),
        (_("Description"), "description"),
    ]
    action_method = "detail_view_actions"


@method_decorator(login_required, name="dispatch")
@method_decorator(
    permission_required(perm="hris_organization.view_group"), name="dispatch"
)
class GroupDetailView(HorillaDetailedView):
    model = Group
    title = _("Group Details")
    header = {}
    body = [
        (_("Name"), "name"),
        (_("Code"), "code"),
        (_("Section"), "section_id"),
        (_("Department"), "section_department"),
        (_("Company"), "company_names"),
        (_("Status"), "status"),
        (_("Effective From"), "effective_from"),
        (_("Effective To"), "effective_to"),
        (_("Description"), "description"),
    ]
    action_method = "detail_view_actions"


@method_decorator(login_required, name="dispatch")
class SectionFormView(AddOrChangePermissionMixin, HorillaFormView):
    add_perm = "hris_organization.add_section"
    change_perm = "hris_organization.change_section"
    model = Section
    form_class = SectionForm
    new_display_title = _("Create Section")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if self.form.instance.pk:
            self.form_class.verbose_name = _("Update Section")
        return context

    def form_valid(self, form: SectionForm) -> HttpResponse:
        is_update = bool(form.instance.pk)
        try:
            form.save()
        except ValidationError as exc:
            _add_service_errors(form, exc)
            return self.form_invalid(form)
        message = (
            _("Section updated.")
            if is_update
            else _("Section has been created successfully!")
        )
        messages.success(self.request, message)
        return self.HttpResponse()


@method_decorator(login_required, name="dispatch")
class GroupFormView(AddOrChangePermissionMixin, HorillaFormView):
    add_perm = "hris_organization.add_group"
    change_perm = "hris_organization.change_group"
    model = Group
    form_class = GroupForm
    new_display_title = _("Create Group")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if self.form.instance.pk:
            self.form_class.verbose_name = _("Update Group")
        return context

    def form_valid(self, form: GroupForm) -> HttpResponse:
        is_update = bool(form.instance.pk)
        try:
            form.save()
        except ValidationError as exc:
            _add_service_errors(form, exc)
            return self.form_invalid(form)
        message = (
            _("Group updated.")
            if is_update
            else _("Group has been created successfully!")
        )
        messages.success(self.request, message)
        return self.HttpResponse()


@method_decorator(login_required, name="dispatch")
@method_decorator(
    permission_required(perm="hris_organization.view_jobtitle"), name="dispatch"
)
class JobTitleListView(OrganizationListView):
    model = JobTitle
    filter_class = JobTitleViewFilter
    columns = [
        (_("Job Title"), "name"),
        (_("Code"), "code"),
        (_("Group"), "group_id"),
        (_("Section"), "group_section"),
        (_("Department"), "group_department"),
        (_("Company"), "company_names"),
        (_("Status"), "status"),
    ]
    sortby_mapping = [
        (_("Job Title"), "name"),
        (_("Code"), "code"),
        (_("Group"), "group_id__name"),
    ]

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.search_url = reverse("organization-job-title-list")
        if self.request.user.has_perm("hris_organization.change_jobtitle"):
            self.action_method = "actions"


@method_decorator(login_required, name="dispatch")
@method_decorator(
    permission_required(perm="hris_organization.view_jobtitle"), name="dispatch"
)
class JobTitleNavView(HorillaNavView):
    nav_title = _("Job Titles")
    filter_instance = JobTitleViewFilter()
    filter_body_template = "hris_organization/job_title_filter.html"
    template_name = "generic/inline_nav.html"
    search_swap_target = "#listContainer"

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.search_url = reverse("organization-job-title-list")
        if self.request.user.has_perm("hris_organization.add_jobtitle"):
            self.create_attrs = f"""
                onclick="event.stopPropagation();"
                hx-get="{reverse('organization-job-title-create')}"
                hx-target="#genericModalBody"
                data-toggle="oh-modal-toggle"
                data-target="#genericModal"
            """


@method_decorator(login_required, name="dispatch")
@method_decorator(
    permission_required(perm="hris_organization.view_jobtitle"), name="dispatch"
)
class JobTitleDetailView(HorillaDetailedView):
    model = JobTitle
    title = _("Job Title Details")
    header = {}
    body = [
        (_("Name"), "name"),
        (_("Code"), "code"),
        (_("Group"), "group_id"),
        (_("Section"), "group_section"),
        (_("Department"), "group_department"),
        (_("Company"), "company_names"),
        (_("Status"), "status"),
        (_("Effective From"), "effective_from"),
        (_("Effective To"), "effective_to"),
        (_("Description"), "description"),
    ]
    action_method = "detail_view_actions"


@method_decorator(login_required, name="dispatch")
class JobTitleFormView(AddOrChangePermissionMixin, HorillaFormView):
    add_perm = "hris_organization.add_jobtitle"
    change_perm = "hris_organization.change_jobtitle"
    model = JobTitle
    form_class = JobTitleForm
    new_display_title = _("Create Job Title")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if self.form.instance.pk:
            self.form_class.verbose_name = _("Update Job Title")
        return context

    def form_valid(self, form: JobTitleForm) -> HttpResponse:
        is_update = bool(form.instance.pk)
        try:
            form.save()
        except ValidationError as exc:
            _add_service_errors(form, exc)
            return self.form_invalid(form)
        message = (
            _("Job title updated.")
            if is_update
            else _("Job title has been created successfully!")
        )
        messages.success(self.request, message)
        return self.HttpResponse()
