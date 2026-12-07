"""Business services for organization structure validation."""

from __future__ import annotations

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils.translation import gettext_lazy as _


def _company_ids(manager):
    return set(manager.values_list("id", flat=True))


def _persisted_fk_id(instance, field_name):
    """Return the persisted FK id for an existing row, or ``None`` for a new row."""
    if instance._state.adding or not instance.pk:
        return None
    return (
        instance.__class__._base_manager.filter(pk=instance.pk)
        .values_list(field_name, flat=True)
        .first()
    )


def _persisted_mapping_ids(mapping):
    """Return the persisted ``(job_position_id, job_title_id)`` pair, if any."""
    if mapping._state.adding or not mapping.pk:
        return None
    return (
        mapping.__class__._base_manager.filter(pk=mapping.pk)
        .values_list("job_position", "job_title")
        .first()
    )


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

    # Lock by primary key through the base manager: the tenant-scoped manager
    # adds a DISTINCT join for the company M2M, and PostgreSQL rejects
    # SELECT ... FOR UPDATE together with DISTINCT.
    Department._base_manager.select_for_update().filter(
        pk=section.department_id_id
    ).first()
    section.full_clean()

    dept_company_ids = _company_ids(section.department_id.company_id)
    requested = set(company_ids or [])
    _validate_company_subset(requested, dept_company_ids, child_label="Section", parent_label="Department")

    section.save()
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

    section = (
        Section._base_manager.select_for_update()
        .filter(pk=group.section_id_id)
        .first()
    )
    if section is not None and not section.is_active:
        persisted_parent_id = _persisted_fk_id(group, "section_id")
        if group._state.adding:
            raise ValidationError(
                {"section_id": _("Cannot create a group under an inactive section.")}
            )
        if persisted_parent_id != section.pk:
            raise ValidationError(
                {"section_id": _("Cannot move a group to an inactive section.")}
            )
    group.full_clean()

    section_company_ids = _company_ids(group.section_id.company_id)
    requested = set(company_ids or [])
    _validate_company_subset(requested, section_company_ids, child_label="Group", parent_label="Section")

    group.save()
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

    group = (
        Group._base_manager.select_for_update()
        .filter(pk=job_title.group_id_id)
        .first()
    )
    if group is not None and not group.is_active:
        persisted_parent_id = _persisted_fk_id(job_title, "group_id")
        if job_title._state.adding:
            raise ValidationError(
                {
                    "group_id": _(
                        "Cannot create a job title under an inactive group."
                    )
                }
            )
        if persisted_parent_id != group.pk:
            raise ValidationError(
                {"group_id": _("Cannot move a job title to an inactive group.")}
            )
    job_title.full_clean()

    group_company_ids = _company_ids(job_title.group_id.company_id)
    requested = set(company_ids or [])
    _validate_company_subset(
        requested, group_company_ids, child_label="JobTitle", parent_label="Group"
    )

    job_title.save()
    job_title.company_id.set(requested)
    if actor and getattr(actor, "is_authenticated", False):
        job_title.created_by = job_title.created_by or actor
        job_title.modified_by = actor
        job_title.save(update_fields=["created_by", "modified_by"])
    return job_title


def _validate_taxonomy_company_uniqueness(model, instance, requested_company_ids, *, label):
    if not requested_company_ids:
        raise ValidationError({"company_id": _("At least one company scope is required.")})
    name_qs = model.objects.filter(name=instance.name, company_id__in=requested_company_ids)
    if instance.pk:
        name_qs = name_qs.exclude(pk=instance.pk)
    if name_qs.exists():
        raise ValidationError({"name": _("%(label)s name must be unique within company scope.") % {"label": label}})

    if instance.code:
        code_qs = model.objects.filter(code=instance.code, company_id__in=requested_company_ids)
        if instance.pk:
            code_qs = code_qs.exclude(pk=instance.pk)
        if code_qs.exists():
            raise ValidationError({"code": _("%(label)s code must be unique within company scope.") % {"label": label}})


@transaction.atomic
def save_job_level(job_level, *, company_ids, actor=None):
    from .models import JobLevel

    job_level.full_clean()
    requested = set(company_ids or [])
    _validate_taxonomy_company_uniqueness(JobLevel, job_level, requested, label="JobLevel")
    job_level.save()
    job_level.company_id.set(requested)
    if actor and getattr(actor, "is_authenticated", False):
        job_level.created_by = job_level.created_by or actor
        job_level.modified_by = actor
        job_level.save(update_fields=["created_by", "modified_by"])
    return job_level


@transaction.atomic
def save_grade(grade, *, company_ids, actor=None):
    from .models import Grade

    grade.full_clean()
    requested = set(company_ids or [])
    _validate_taxonomy_company_uniqueness(Grade, grade, requested, label="Grade")
    grade.save()
    grade.company_id.set(requested)
    if actor and getattr(actor, "is_authenticated", False):
        grade.created_by = grade.created_by or actor
        grade.modified_by = actor
        grade.save(update_fields=["created_by", "modified_by"])
    return grade


@transaction.atomic
def save_position_title_mapping(mapping, *, actor=None):
    from base.models import JobPosition

    from .models import JobTitle

    if not mapping.job_position_id or not mapping.job_title_id:
        raise ValidationError(
            {"job_position": _("Both a Position and a JobTitle are required.")}
        )

    JobPosition._base_manager.select_for_update().filter(
        pk=mapping.job_position_id
    ).first()
    job_title = (
        JobTitle._base_manager.select_for_update()
        .filter(pk=mapping.job_title_id)
        .first()
    )
    if job_title is not None and not job_title.is_active:
        persisted_ids = _persisted_mapping_ids(mapping)
        requested_ids = (mapping.job_position_id, mapping.job_title_id)
        if mapping._state.adding:
            raise ValidationError(
                {
                    "job_title": _(
                        "Cannot create a mapping to an inactive job title."
                    )
                }
            )
        if persisted_ids != requested_ids:
            raise ValidationError(
                {
                    "job_title": _(
                        "Cannot change a position title mapping to an inactive "
                        "job title."
                    )
                }
            )

    mapping.full_clean()

    job_position = mapping.job_position
    job_title = mapping.job_title
    title_department = job_title.group_id.section_id.department_id
    if job_position.department_id_id != title_department.id:
        raise ValidationError(
            {"job_title": _("JobTitle department must match the Position department.")}
        )

    position_companies = set(job_position.company_id.values_list("id", flat=True))
    if not position_companies:
        position_companies = set(
            job_position.department_id.company_id.values_list("id", flat=True)
        )
    title_companies = set(job_title.company_id.values_list("id", flat=True))

    if not position_companies or not title_companies:
        raise ValidationError(
            {"job_title": _("Position and JobTitle must both have a company scope.")}
        )
    if not title_companies.issubset(position_companies):
        raise ValidationError(
            {"job_title": _("JobTitle company scope must be within Position company scope.")}
        )

    if actor is not None and getattr(actor, "is_authenticated", False):
        mapping.mapped_by = actor
    mapping.save()
    return mapping
