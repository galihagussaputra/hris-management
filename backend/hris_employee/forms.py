"""Forms for Employee Management screens."""

from __future__ import annotations

from django import forms
from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils.translation import gettext_lazy as _

from employee.models import Employee
from horilla.horilla_middlewares import _thread_locals
from django.urls import reverse_lazy
from django import forms

from hris_organization.models import Grade, Group, JobLevel, JobTitle, Section

from .models import (
    EmployeeDocumentMetadata,
    EmployeeLifecycleStatus,
    EmployeeOrgAssignment,
    EmployeeReportingAssignment,
)
from .services import (
    register_employee_document,
    save_org_assignment,
    save_reporting_assignment,
    transition_lifecycle,
)


def _active_qs(model):
    return model.objects.filter(is_active=True)


def _add_service_errors(form, exc):
    detail = getattr(exc, "message_dict", None)
    if detail:
        for field, messages in detail.items():
            target = field if field in form.fields else "__all__"
            for message in messages:
                form.add_error(target, message)
        return
    for message in getattr(exc, "messages", [str(exc)]):
        form.add_error(None, message)


class LifecycleForm(forms.ModelForm):
    class Meta:
        model = EmployeeLifecycleStatus
        fields = ["employee", "status", "effective_from", "reason"]
        widgets = {"effective_from": forms.DateInput(attrs={"type": "date"})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["employee"].queryset = Employee.objects.entire()
        request = getattr(_thread_locals, "request", None)
        if request is not None:
            self.request = request

    def clean(self):
        cleaned = super().clean()
        if self.errors:
            return cleaned
        try:
            self._result = transition_lifecycle(
                cleaned["employee"],
                cleaned["status"],
                effective_from=cleaned.get("effective_from"),
                reason=cleaned.get("reason", ""),
                actor=getattr(getattr(self, "request", None), "user", None),
            )
        except DjangoValidationError as exc:
            _add_service_errors(self, exc)
        return cleaned

    def save(self, commit=True):
        return self._result


class OrgAssignmentForm(forms.ModelForm):
    class Meta:
        model = EmployeeOrgAssignment
        fields = [
            "employee",
            "section",
            "group",
            "job_title",
            "job_level",
            "grade",
            "effective_from",
            "effective_to",
            "note",
        ]
        widgets = {
            "effective_from": forms.DateInput(attrs={"type": "date"}),
            "effective_to": forms.DateInput(attrs={"type": "date"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["employee"].queryset = Employee.objects.entire()
        self.fields["section"].queryset = _active_qs(Section)
        self.fields["group"].queryset = _active_qs(Group)
        self.fields["job_title"].queryset = _active_qs(JobTitle)
        self.fields["job_level"].queryset = _active_qs(JobLevel)
        self.fields["grade"].queryset = _active_qs(Grade)
        request = getattr(_thread_locals, "request", None)
        if request is not None:
            self.request = request

    def clean(self):
        cleaned = super().clean()
        if self.errors:
            return cleaned
        try:
            self._result = save_org_assignment(
                cleaned["employee"],
                cleaned,
                actor=getattr(getattr(self, "request", None), "user", None),
            )
        except DjangoValidationError as exc:
            _add_service_errors(self, exc)
        return cleaned

    def save(self, commit=True):
        return self._result


class ReportingAssignmentForm(forms.ModelForm):
    class Meta:
        model = EmployeeReportingAssignment
        fields = ["employee", "manager", "effective_from", "effective_to", "note"]
        widgets = {
            "effective_from": forms.DateInput(attrs={"type": "date"}),
            "effective_to": forms.DateInput(attrs={"type": "date"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        employees = Employee.objects.entire()
        self.fields["employee"].queryset = employees
        self.fields["manager"].queryset = employees
        request = getattr(_thread_locals, "request", None)
        if request is not None:
            self.request = request

    def clean(self):
        cleaned = super().clean()
        if self.errors:
            return cleaned
        try:
            self._result = save_reporting_assignment(
                cleaned["employee"],
                cleaned.get("manager"),
                cleaned,
                actor=getattr(getattr(self, "request", None), "user", None),
            )
        except DjangoValidationError as exc:
            _add_service_errors(self, exc)
        return cleaned

    def save(self, commit=True):
        return self._result


class DocumentMetadataForm(forms.ModelForm):
    document_file = forms.FileField(label=_("Document File"))

    class Meta:
        model = EmployeeDocumentMetadata
        fields = ["employee", "category", "sensitivity"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["employee"].queryset = Employee.objects.entire()
        self.fields["title"] = forms.CharField(label=_("Title"), min_length=3)
        # reorder
        order = ["employee", "title", "document_file", "category", "sensitivity"]
        self.fields = {k: self.fields[k] for k in order if k in self.fields}
        request = getattr(_thread_locals, "request", None)
        if request is not None:
            self.request = request

    def clean(self):
        cleaned = super().clean()
        if self.errors:
            return cleaned
        file = self.files.get("document_file")
        try:
            self._result = register_employee_document(
                cleaned["employee"],
                file,
                title=cleaned.get("title", ""),
                category=cleaned.get("category", ""),
                sensitivity=cleaned.get("sensitivity", "internal"),
                actor=getattr(getattr(self, "request", None), "user", None),
            )
        except DjangoValidationError as exc:
            _add_service_errors(self, exc)
        return cleaned

    def save(self, commit=True):
        return self._result
