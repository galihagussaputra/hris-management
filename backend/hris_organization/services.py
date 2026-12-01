"""Business services for organization structure validation."""

from __future__ import annotations

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils.translation import gettext_lazy as _


def _company_ids(manager):
    return set(manager.values_list("id", flat=True))


def _validate_company_subset(child_ids, parent_ids, *, child_label, parent_label):
    if not child_ids:
        raise ValidationError({"company_id": _("At least one company scope is required.")})
    missing = child_ids - parent_ids
    if missing:
        raise ValidationError(
            {
                "company_id": _(
                    "%(child)s company scope must be within %(parent)s company scope."
                )
                % {"child": child_label, "parent": parent_label}
            }
        )


@transaction.atomic
def save_section(section, *, company_ids, actor=None):
    from base.models import Department

    if not section.department_id_id:
        raise ValidationError({"department_id": _("Department is required.")})

    Department.objects.select_for_update().filter(pk=section.department_id_id).first()
    section.full_clean()
    section.save()

    dept_company_ids = _company_ids(section.department_id.company_id)
    requested = set(company_ids or [])
    _validate_company_subset(requested, dept_company_ids, child_label="Section", parent_label="Department")

    section.company_id.set(requested)
    if actor and getattr(actor, "is_authenticated", False):
        section.created_by = section.created_by or actor
        section.modified_by = actor
        section.save(update_fields=["created_by", "modified_by"])
    return section


@transaction.atomic
def save_group(group, *, company_ids, actor=None):
    from .models import Section

    if not group.section_id_id:
        raise ValidationError({"section_id": _("Section is required.")})

    Section.objects.select_for_update().filter(pk=group.section_id_id).first()
    group.full_clean()
    group.save()

    section_company_ids = _company_ids(group.section_id.company_id)
    requested = set(company_ids or [])
    _validate_company_subset(requested, section_company_ids, child_label="Group", parent_label="Section")

    group.company_id.set(requested)
    if actor and getattr(actor, "is_authenticated", False):
        group.created_by = group.created_by or actor
        group.modified_by = actor
        group.save(update_fields=["created_by", "modified_by"])
    return group


@transaction.atomic
def save_job_title(job_title, *, company_ids, actor=None):
    from .models import Group

    if not job_title.group_id_id:
        raise ValidationError({"group_id": _("Group is required.")})

    Group.objects.select_for_update().filter(pk=job_title.group_id_id).first()
    job_title.full_clean()
    job_title.save()

    group_company_ids = _company_ids(job_title.group_id.company_id)
    requested = set(company_ids or [])
    _validate_company_subset(
        requested, group_company_ids, child_label="JobTitle", parent_label="Group"
    )

    job_title.company_id.set(requested)
    if actor and getattr(actor, "is_authenticated", False):
        job_title.created_by = job_title.created_by or actor
        job_title.modified_by = actor
        job_title.save(update_fields=["created_by", "modified_by"])
    return job_title
