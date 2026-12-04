"""Web entry points for the organization structure settings pages."""

from __future__ import annotations

from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, render
from django.utils.translation import gettext as _

from horilla.horilla_middlewares import get_selected_company

from .models import (
    Grade,
    Group,
    JobLevel,
    JobTitle,
    PositionTitleMapping,
    Section,
)


@login_required
@permission_required("hris_organization.view_section", raise_exception=True)
def section_settings(request):
    return render(request, "hris_organization/section.html")


@login_required
@permission_required("hris_organization.view_group", raise_exception=True)
def group_settings(request):
    return render(request, "hris_organization/group.html")


@login_required
@permission_required("hris_organization.view_jobtitle", raise_exception=True)
def job_title_settings(request):
    return render(request, "hris_organization/job_title.html")


@login_required
@permission_required("hris_organization.view_joblevel", raise_exception=True)
def job_level_settings(request):
    return render(request, "hris_organization/job_level.html")


@login_required
@permission_required("hris_organization.view_grade", raise_exception=True)
def grade_settings(request):
    return render(request, "hris_organization/grade.html")


@login_required
@permission_required(
    "hris_organization.view_positiontitlemapping", raise_exception=True
)
def position_title_mapping_settings(request):
    return render(request, "hris_organization/position_title_mapping.html")


def _toggle_active(request, model, pk, label):
    instance = get_object_or_404(model.objects.get_queryset(), pk=pk)
    instance.is_active = not instance.is_active
    instance.save(update_fields=["is_active"])
    state = _("active") if instance.is_active else _("archived")
    messages.success(request, _("%(label)s is now %(state)s.") % {"label": label, "state": state})
    return HttpResponse()


@login_required
@permission_required("hris_organization.change_section", raise_exception=True)
def section_archive(request, pk):
    return _toggle_active(request, Section, pk, _("Section"))


@login_required
@permission_required("hris_organization.change_group", raise_exception=True)
def group_archive(request, pk):
    return _toggle_active(request, Group, pk, _("Group"))


@login_required
@permission_required("hris_organization.change_jobtitle", raise_exception=True)
def job_title_archive(request, pk):
    return _toggle_active(request, JobTitle, pk, _("Job title"))


@login_required
@permission_required("hris_organization.change_joblevel", raise_exception=True)
def job_level_archive(request, pk):
    return _toggle_active(request, JobLevel, pk, _("Job level"))


@login_required
@permission_required("hris_organization.change_grade", raise_exception=True)
def grade_archive(request, pk):
    return _toggle_active(request, Grade, pk, _("Grade"))


def _mapping_queryset(request):
    queryset = PositionTitleMapping.objects.all()
    company = get_selected_company()
    if not company:
        return queryset if request.user.is_superuser else queryset.none()
    if company == "all":
        if request.user.is_superuser:
            return queryset
        allowed = getattr(request, "all_my_company_ids", None)
        if allowed is None:
            allowed = getattr(request, "allowed_company_ids", None)
        return queryset.filter(job_title__company_id__in=allowed or [])
    return queryset.filter(job_title__company_id=company)


@login_required
@permission_required(
    "hris_organization.delete_positiontitlemapping", raise_exception=True
)
def position_title_mapping_delete(request, pk):
    mapping = get_object_or_404(_mapping_queryset(request), pk=pk)
    mapping.delete()
    messages.success(request, _("Position title mapping removed."))
    return HttpResponse()
