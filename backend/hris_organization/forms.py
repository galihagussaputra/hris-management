"""Forms for the first-party organization structure screens."""

from __future__ import annotations

from django import forms
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from base.methods import reload_queryset
from base.models import Company, Department, JobPosition
from horilla.horilla_middlewares import _thread_locals

from .models import Grade, Group, JobLevel, JobTitle, PositionTitleMapping, Section
from .services import (
    save_grade,
    save_group,
    save_job_level,
    save_job_title,
    save_position_title_mapping,
    save_section,
)


def _current_actor():
    request = getattr(_thread_locals, "request", None)
    user = getattr(request, "user", None)
    if user is not None and getattr(user, "is_authenticated", False):
        return user
    return None


def _selectable_parents(model, current_id=None):
    """Active parents for new rows, plus the current parent when editing.

    ``current_id`` keeps an existing inactive relationship visible so a
    historical record can still be edited without silently re-pointing it.
    """
    if current_id:
        return model.objects.filter(Q(is_active=True) | Q(pk=current_id))
    return model.objects.filter(is_active=True)


class SectionForm(forms.ModelForm):
    """Create/update a Section through the Phase 3A service."""

    company_id = forms.ModelMultipleChoiceField(
        queryset=Company.objects.none(),
        required=True,
        label=_("Company"),
        widget=forms.SelectMultiple(
            attrs={"class": "oh-select oh-select2 w-100", "style": "height:45px;"}
        ),
    )
    department_id = forms.ModelChoiceField(
        queryset=Department.objects.none(),
        required=True,
        label=_("Department"),
        widget=forms.Select(
            attrs={"class": "oh-select oh-select2 w-100", "style": "height:45px;"}
        ),
    )

    cols = {
        "name": 6,
        "code": 6,
        "department_id": 6,
        "company_id": 6,
        "effective_from": 6,
        "effective_to": 6,
        "description": 12,
        "is_active": 12,
    }

    class Meta:
        model = Section
        fields = (
            "name",
            "code",
            "description",
            "department_id",
            "company_id",
            "effective_from",
            "effective_to",
            "is_active",
        )
        widgets = {
            "effective_from": forms.DateInput(attrs={"type": "date"}),
            "effective_to": forms.DateInput(attrs={"type": "date"}),
            "description": forms.Textarea(attrs={"rows": 3}),
        }
        labels = {
            "name": _("Name"),
            "code": _("Code"),
            "description": _("Description"),
            "effective_from": _("Effective From"),
            "effective_to": _("Effective To"),
            "is_active": _("Active"),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        reload_queryset(self.fields)
        if self.instance.pk:
            self.fields["company_id"].initial = self.instance.company_id.all()

    def save(self, commit=True):
        if not commit:
            return super().save(commit=False)
        instance = super().save(commit=False)
        company_ids = [company.pk for company in self.cleaned_data["company_id"]]
        return save_section(instance, company_ids=company_ids, actor=_current_actor())


class GroupForm(forms.ModelForm):
    """Create/update a Group through the Phase 3A service."""

    company_id = forms.ModelMultipleChoiceField(
        queryset=Company.objects.none(),
        required=True,
        label=_("Company"),
        widget=forms.SelectMultiple(
            attrs={"class": "oh-select oh-select2 w-100", "style": "height:45px;"}
        ),
    )
    section_id = forms.ModelChoiceField(
        queryset=Section.objects.none(),
        required=True,
        label=_("Section"),
        widget=forms.Select(
            attrs={"class": "oh-select oh-select2 w-100", "style": "height:45px;"}
        ),
    )

    cols = {
        "name": 6,
        "code": 6,
        "section_id": 6,
        "company_id": 6,
        "effective_from": 6,
        "effective_to": 6,
        "description": 12,
        "is_active": 12,
    }

    class Meta:
        model = Group
        fields = (
            "name",
            "code",
            "description",
            "section_id",
            "company_id",
            "effective_from",
            "effective_to",
            "is_active",
        )
        widgets = {
            "effective_from": forms.DateInput(attrs={"type": "date"}),
            "effective_to": forms.DateInput(attrs={"type": "date"}),
            "description": forms.Textarea(attrs={"rows": 3}),
        }
        labels = {
            "name": _("Name"),
            "code": _("Code"),
            "description": _("Description"),
            "section_id": _("Section"),
            "effective_from": _("Effective From"),
            "effective_to": _("Effective To"),
            "is_active": _("Active"),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        reload_queryset(self.fields)
        current_section_id = (
            self.instance.section_id_id if self.instance.pk else None
        )
        self.fields["section_id"].queryset = _selectable_parents(
            Section, current_section_id
        )
        if self.instance.pk:
            self.fields["company_id"].initial = self.instance.company_id.all()
            if self.instance.section_id_id:
                self.fields["company_id"].queryset = self.fields[
                    "company_id"
                ].queryset.filter(
                    pk__in=self.instance.section_id.company_id.values_list(
                        "pk", flat=True
                    )
                )

    def save(self, commit=True):
        if not commit:
            return super().save(commit=False)
        instance = super().save(commit=False)
        company_ids = [company.pk for company in self.cleaned_data["company_id"]]
        return save_group(instance, company_ids=company_ids, actor=_current_actor())


class JobTitleForm(forms.ModelForm):
    """Create/update a JobTitle through the Phase 3A service."""

    company_id = forms.ModelMultipleChoiceField(
        queryset=Company.objects.none(),
        required=True,
        label=_("Company"),
        widget=forms.SelectMultiple(
            attrs={"class": "oh-select oh-select2 w-100", "style": "height:45px;"}
        ),
    )
    group_id = forms.ModelChoiceField(
        queryset=Group.objects.none(),
        required=True,
        label=_("Group"),
        widget=forms.Select(
            attrs={"class": "oh-select oh-select2 w-100", "style": "height:45px;"}
        ),
    )

    cols = {
        "name": 6,
        "code": 6,
        "group_id": 6,
        "company_id": 6,
        "effective_from": 6,
        "effective_to": 6,
        "description": 12,
        "is_active": 12,
    }

    class Meta:
        model = JobTitle
        fields = (
            "name",
            "code",
            "description",
            "group_id",
            "company_id",
            "effective_from",
            "effective_to",
            "is_active",
        )
        widgets = {
            "effective_from": forms.DateInput(attrs={"type": "date"}),
            "effective_to": forms.DateInput(attrs={"type": "date"}),
            "description": forms.Textarea(attrs={"rows": 3}),
        }
        labels = {
            "name": _("Name"),
            "code": _("Code"),
            "description": _("Description"),
            "group_id": _("Group"),
            "effective_from": _("Effective From"),
            "effective_to": _("Effective To"),
            "is_active": _("Active"),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        reload_queryset(self.fields)
        current_group_id = self.instance.group_id_id if self.instance.pk else None
        self.fields["group_id"].queryset = _selectable_parents(
            Group, current_group_id
        )
        if self.instance.pk:
            self.fields["company_id"].initial = self.instance.company_id.all()
            if self.instance.group_id_id:
                self.fields["company_id"].queryset = self.fields[
                    "company_id"
                ].queryset.filter(
                    pk__in=self.instance.group_id.company_id.values_list(
                        "pk", flat=True
                    )
                )

    def save(self, commit=True):
        if not commit:
            return super().save(commit=False)
        instance = super().save(commit=False)
        company_ids = [company.pk for company in self.cleaned_data["company_id"]]
        return save_job_title(
            instance, company_ids=company_ids, actor=_current_actor()
        )


class JobLevelForm(forms.ModelForm):
    """Create/update a JobLevel through the Phase 3A service."""

    company_id = forms.ModelMultipleChoiceField(
        queryset=Company.objects.none(),
        required=True,
        label=_("Company"),
        widget=forms.SelectMultiple(
            attrs={"class": "oh-select oh-select2 w-100", "style": "height:45px;"}
        ),
    )

    cols = {
        "name": 6,
        "code": 6,
        "company_id": 6,
        "effective_from": 6,
        "effective_to": 6,
        "description": 12,
        "is_active": 12,
    }

    class Meta:
        model = JobLevel
        fields = (
            "name",
            "code",
            "description",
            "company_id",
            "effective_from",
            "effective_to",
            "is_active",
        )
        widgets = {
            "effective_from": forms.DateInput(attrs={"type": "date"}),
            "effective_to": forms.DateInput(attrs={"type": "date"}),
            "description": forms.Textarea(attrs={"rows": 3}),
        }
        labels = {
            "name": _("Name"),
            "code": _("Code"),
            "description": _("Description"),
            "effective_from": _("Effective From"),
            "effective_to": _("Effective To"),
            "is_active": _("Active"),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        reload_queryset(self.fields)
        if self.instance.pk:
            self.fields["company_id"].initial = self.instance.company_id.all()

    def save(self, commit=True):
        if not commit:
            return super().save(commit=False)
        instance = super().save(commit=False)
        company_ids = [company.pk for company in self.cleaned_data["company_id"]]
        return save_job_level(
            instance, company_ids=company_ids, actor=_current_actor()
        )


class GradeForm(forms.ModelForm):
    """Create/update a Grade through the Phase 3A service."""

    company_id = forms.ModelMultipleChoiceField(
        queryset=Company.objects.none(),
        required=True,
        label=_("Company"),
        widget=forms.SelectMultiple(
            attrs={"class": "oh-select oh-select2 w-100", "style": "height:45px;"}
        ),
    )

    cols = {
        "name": 6,
        "code": 6,
        "company_id": 6,
        "effective_from": 6,
        "effective_to": 6,
        "description": 12,
        "is_active": 12,
    }

    class Meta:
        model = Grade
        fields = (
            "name",
            "code",
            "description",
            "company_id",
            "effective_from",
            "effective_to",
            "is_active",
        )
        widgets = {
            "effective_from": forms.DateInput(attrs={"type": "date"}),
            "effective_to": forms.DateInput(attrs={"type": "date"}),
            "description": forms.Textarea(attrs={"rows": 3}),
        }
        labels = {
            "name": _("Name"),
            "code": _("Code"),
            "description": _("Description"),
            "effective_from": _("Effective From"),
            "effective_to": _("Effective To"),
            "is_active": _("Active"),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        reload_queryset(self.fields)
        if self.instance.pk:
            self.fields["company_id"].initial = self.instance.company_id.all()

    def save(self, commit=True):
        if not commit:
            return super().save(commit=False)
        instance = super().save(commit=False)
        company_ids = [company.pk for company in self.cleaned_data["company_id"]]
        return save_grade(instance, company_ids=company_ids, actor=_current_actor())


class PositionTitleMappingForm(forms.ModelForm):
    """Create/update the compatibility bridge through the Phase 3A service."""

    job_position = forms.ModelChoiceField(
        queryset=JobPosition.objects.none(),
        required=True,
        label=_("Job Position"),
        widget=forms.Select(
            attrs={"class": "oh-select oh-select2 w-100", "style": "height:45px;"}
        ),
    )
    job_title = forms.ModelChoiceField(
        queryset=JobTitle.objects.none(),
        required=True,
        label=_("Job Title"),
        widget=forms.Select(
            attrs={"class": "oh-select oh-select2 w-100", "style": "height:45px;"}
        ),
    )

    cols = {
        "job_position": 6,
        "job_title": 6,
    }

    class Meta:
        model = PositionTitleMapping
        fields = ("job_position", "job_title")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        reload_queryset(self.fields)
        current_title_id = (
            self.instance.job_title_id if self.instance.pk else None
        )
        self.fields["job_title"].queryset = _selectable_parents(
            JobTitle, current_title_id
        )
        if self.instance.pk:
            self.fields["job_position"].initial = self.instance.job_position
            self.fields["job_title"].initial = self.instance.job_title

    def save(self, commit=True):
        if not commit:
            return super().save(commit=False)
        instance = super().save(commit=False)
        return save_position_title_mapping(
            instance, actor=_current_actor()
        )
