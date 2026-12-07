"""Archived organization nodes cannot be used for new relationships.

The service layer is authoritative: active parents are required for new
children and new mappings, while an existing inactive relationship stays
editable/deletable so historical rows are preserved.
"""

from __future__ import annotations

from django.contrib.auth.models import Permission
from django.core.exceptions import ValidationError
from django.test import TestCase
from rest_framework.test import APIClient

from base.models import Company, Department, JobPosition
from horilla.horilla_middlewares import set_selected_company
from horilla.testkit import make_company, make_employee, make_user

from hris_organization.forms import (
    GroupForm,
    JobTitleForm,
    PositionTitleMappingForm,
)
from hris_organization.models import (
    Group,
    JobTitle,
    PositionTitleMapping,
    Section,
)
from hris_organization.services import (
    save_group,
    save_job_title,
    save_position_title_mapping,
    save_section,
)

GROUP_LIST = "/api/v1/organization/groups/"
JOB_TITLE_LIST = "/api/v1/organization/job-titles/"
MAPPING_LIST = "/api/v1/organization/position-title-mappings/"
LOGIN_URL = "/api/v1/auth/login/"


def archive(instance):
    instance.is_active = False
    instance.save(update_fields=["is_active"])
    instance.refresh_from_db()
    return instance


def org_permissions(*codenames):
    return list(
        Permission.objects.filter(
            content_type__app_label="hris_organization",
            codename__in=codenames,
        )
    )


class ArchivedRelationshipFixture(TestCase):
    def setUp(self):
        self.company = Company.objects.create(company="Archived Co", address="Addr")
        self.department = Department.objects.create(department="Engineering")
        self.department.company_id.set([self.company])
        self.section = save_section(
            Section(name="Platform", department_id=self.department),
            company_ids=[self.company.id],
        )
        self.group = save_group(
            Group(name="Backend", section_id=self.section),
            company_ids=[self.company.id],
        )
        self.title = save_job_title(
            JobTitle(name="Engineer", group_id=self.group),
            company_ids=[self.company.id],
        )
        self.position = JobPosition.objects.create(
            job_position="Engineer Seat", department_id=self.department
        )
        self.position.company_id.set([self.company.id])


class ArchivedGroupRuleTests(ArchivedRelationshipFixture):
    def test_create_group_under_active_section_succeeds(self):
        group = save_group(
            Group(name="Data", section_id=self.section),
            company_ids=[self.company.id],
        )
        self.assertTrue(Group.objects.filter(pk=group.pk).exists())

    def test_create_group_under_inactive_section_fails(self):
        archive(self.section)
        with self.assertRaises(ValidationError) as raised:
            save_group(
                Group(name="Data", section_id=self.section),
                company_ids=[self.company.id],
            )
        self.assertIn("section_id", raised.exception.message_dict)
        self.assertFalse(Group.objects.filter(name="Data").exists())

    def test_update_group_keeping_inactive_section_succeeds(self):
        archive(self.section)
        self.group.name = "Backend Renamed"
        save_group(self.group, company_ids=[self.company.id])
        self.group.refresh_from_db()
        self.assertEqual(self.group.name, "Backend Renamed")
        self.assertEqual(self.group.section_id, self.section)

    def test_reparent_group_to_different_inactive_section_fails(self):
        other_section = save_section(
            Section(name="Other", department_id=self.department),
            company_ids=[self.company.id],
        )
        archive(self.section)
        archive(other_section)

        self.group.section_id = other_section
        with self.assertRaises(ValidationError) as raised:
            save_group(self.group, company_ids=[self.company.id])
        self.assertIn("section_id", raised.exception.message_dict)
        self.group.refresh_from_db()
        self.assertEqual(self.group.section_id, self.section)

    def test_reparent_group_from_inactive_to_active_section_succeeds(self):
        archive(self.section)
        active_section = save_section(
            Section(name="Active", department_id=self.department),
            company_ids=[self.company.id],
        )

        self.group.section_id = active_section
        save_group(self.group, company_ids=[self.company.id])
        self.group.refresh_from_db()
        self.assertEqual(self.group.section_id, active_section)


class ArchivedJobTitleRuleTests(ArchivedRelationshipFixture):
    def test_create_job_title_under_active_group_succeeds(self):
        title = save_job_title(
            JobTitle(name="Data Engineer", group_id=self.group),
            company_ids=[self.company.id],
        )
        self.assertTrue(JobTitle.objects.filter(pk=title.pk).exists())

    def test_create_job_title_under_inactive_group_fails(self):
        archive(self.group)
        with self.assertRaises(ValidationError) as raised:
            save_job_title(
                JobTitle(name="Data Engineer", group_id=self.group),
                company_ids=[self.company.id],
            )
        self.assertIn("group_id", raised.exception.message_dict)
        self.assertFalse(JobTitle.objects.filter(name="Data Engineer").exists())

    def test_update_job_title_keeping_inactive_group_succeeds(self):
        archive(self.group)
        self.title.name = "Engineer Renamed"
        save_job_title(self.title, company_ids=[self.company.id])
        self.title.refresh_from_db()
        self.assertEqual(self.title.name, "Engineer Renamed")
        self.assertEqual(self.title.group_id, self.group)

    def test_reparent_job_title_to_different_inactive_group_fails(self):
        other_group = save_group(
            Group(name="Other Group", section_id=self.section),
            company_ids=[self.company.id],
        )
        archive(self.group)
        archive(other_group)

        self.title.group_id = other_group
        with self.assertRaises(ValidationError) as raised:
            save_job_title(self.title, company_ids=[self.company.id])
        self.assertIn("group_id", raised.exception.message_dict)
        self.title.refresh_from_db()
        self.assertEqual(self.title.group_id, self.group)

    def test_reparent_job_title_from_inactive_to_active_group_succeeds(self):
        archive(self.group)
        active_group = save_group(
            Group(name="Active Group", section_id=self.section),
            company_ids=[self.company.id],
        )

        self.title.group_id = active_group
        save_job_title(self.title, company_ids=[self.company.id])
        self.title.refresh_from_db()
        self.assertEqual(self.title.group_id, active_group)


class ArchivedMappingRuleTests(ArchivedRelationshipFixture):
    def _mapping(self, *, position=None, title=None):
        return save_position_title_mapping(
            PositionTitleMapping(
                job_position=position or self.position,
                job_title=title or self.title,
            )
        )

    def _other_position(self, name="Other Seat"):
        position = JobPosition.objects.create(
            job_position=name, department_id=self.department
        )
        position.company_id.set([self.company.id])
        return position

    def test_create_mapping_to_active_title_succeeds(self):
        mapping = self._mapping()
        self.assertTrue(PositionTitleMapping.objects.filter(pk=mapping.pk).exists())

    def test_create_mapping_to_inactive_title_fails(self):
        archive(self.title)
        with self.assertRaises(ValidationError) as raised:
            self._mapping()
        self.assertIn("job_title", raised.exception.message_dict)
        self.assertFalse(PositionTitleMapping.objects.exists())

    def test_existing_mapping_to_inactive_title_remains_readable(self):
        mapping = self._mapping()
        archive(self.title)

        stored = PositionTitleMapping.objects.get(pk=mapping.pk)
        self.assertEqual(stored.job_title_id, self.title.pk)
        self.assertEqual(stored.job_title, self.title)
        self.assertEqual(stored.job_position_id, self.position.pk)

    def test_existing_mapping_to_inactive_title_remains_deletable(self):
        mapping = self._mapping()
        archive(self.title)

        mapping.delete()
        self.assertFalse(PositionTitleMapping.objects.filter(pk=mapping.pk).exists())
        self.assertTrue(JobPosition.objects.filter(pk=self.position.pk).exists())
        self.assertTrue(JobTitle.objects.filter(pk=self.title.pk).exists())

    def test_repoint_inactive_title_mapping_to_different_position_fails(self):
        mapping = self._mapping()
        archive(self.title)
        other_position = self._other_position()

        mapping.job_position = other_position
        with self.assertRaises(ValidationError) as raised:
            save_position_title_mapping(mapping)
        self.assertIn("job_title", raised.exception.message_dict)

        stored = PositionTitleMapping.objects.get(pk=mapping.pk)
        self.assertEqual(stored.job_position_id, self.position.pk)

    def test_update_mapping_keeping_inactive_title_and_position_succeeds(self):
        mapping = self._mapping()
        archive(self.title)

        # A metadata-only resave must not be treated as a new relationship.
        save_position_title_mapping(mapping)
        stored = PositionTitleMapping.objects.get(pk=mapping.pk)
        self.assertEqual(stored.job_title_id, self.title.pk)
        self.assertEqual(stored.job_position_id, self.position.pk)

    def test_change_mapping_from_inactive_to_active_title_succeeds(self):
        mapping = self._mapping()
        archive(self.title)
        active_title = save_job_title(
            JobTitle(name="Engineer Active", group_id=self.group),
            company_ids=[self.company.id],
        )

        mapping.job_title = active_title
        save_position_title_mapping(mapping)
        mapping.refresh_from_db()
        self.assertEqual(mapping.job_title, active_title)


class ArchivedRelationshipFormTests(ArchivedRelationshipFixture):
    def test_group_form_excludes_inactive_sections_but_keeps_current(self):
        other_section = save_section(
            Section(name="Other", department_id=self.department),
            company_ids=[self.company.id],
        )
        archive(self.section)
        archive(other_section)

        create_form = GroupForm()
        create_sections = create_form.fields["section_id"].queryset
        self.assertFalse(create_sections.filter(pk=self.section.pk).exists())
        self.assertFalse(create_sections.filter(pk=other_section.pk).exists())

        edit_form = GroupForm(instance=self.group)
        edit_sections = edit_form.fields["section_id"].queryset
        self.assertTrue(edit_sections.filter(pk=self.section.pk).exists())
        self.assertFalse(edit_sections.filter(pk=other_section.pk).exists())
        self.assertEqual(edit_form.initial.get("section_id"), self.section.pk)

    def test_job_title_form_excludes_inactive_groups_but_keeps_current(self):
        other_group = save_group(
            Group(name="Other Group", section_id=self.section),
            company_ids=[self.company.id],
        )
        archive(self.group)
        archive(other_group)

        create_form = JobTitleForm()
        create_groups = create_form.fields["group_id"].queryset
        self.assertFalse(create_groups.filter(pk=self.group.pk).exists())
        self.assertFalse(create_groups.filter(pk=other_group.pk).exists())

        edit_form = JobTitleForm(instance=self.title)
        edit_groups = edit_form.fields["group_id"].queryset
        self.assertTrue(edit_groups.filter(pk=self.group.pk).exists())
        self.assertFalse(edit_groups.filter(pk=other_group.pk).exists())
        self.assertEqual(edit_form.initial.get("group_id"), self.group.pk)

    def test_mapping_form_excludes_inactive_titles_but_keeps_current(self):
        mapping = save_position_title_mapping(
            PositionTitleMapping(
                job_position=self.position, job_title=self.title
            )
        )
        other_title = save_job_title(
            JobTitle(name="Other Title", group_id=self.group),
            company_ids=[self.company.id],
        )
        archive(self.title)
        archive(other_title)

        create_form = PositionTitleMappingForm()
        create_titles = create_form.fields["job_title"].queryset
        self.assertFalse(create_titles.filter(pk=self.title.pk).exists())
        self.assertFalse(create_titles.filter(pk=other_title.pk).exists())

        edit_form = PositionTitleMappingForm(instance=mapping)
        edit_titles = edit_form.fields["job_title"].queryset
        self.assertTrue(edit_titles.filter(pk=self.title.pk).exists())
        self.assertFalse(edit_titles.filter(pk=other_title.pk).exists())
        self.assertEqual(edit_form.initial.get("job_title"), self.title.pk)


class ArchivedRelationshipAPITests(ArchivedRelationshipFixture):
    def setUp(self):
        set_selected_company(None)
        self.company = make_company("Archived API Co")
        self.department = Department.objects.create(department="Engineering")
        self.department.company_id.set([self.company])
        self.section = save_section(
            Section(name="Platform", department_id=self.department),
            company_ids=[self.company.id],
        )
        self.group = save_group(
            Group(name="Backend", section_id=self.section),
            company_ids=[self.company.id],
        )
        self.title = save_job_title(
            JobTitle(name="Engineer", group_id=self.group),
            company_ids=[self.company.id],
        )
        self.position = JobPosition.objects.create(
            job_position="Engineer Seat", department_id=self.department
        )
        self.position.company_id.set([self.company.id])

        self.user = make_user("archived-api-user", password="secret123")
        make_employee(
            company=self.company,
            email="archived-api-user@test.horilla",
            user=self.user,
        )
        self.user.user_permissions.add(
            *org_permissions(
                "view_group",
                "add_group",
                "change_group",
                "view_jobtitle",
                "add_jobtitle",
                "change_jobtitle",
                "view_positiontitlemapping",
                "add_positiontitlemapping",
                "change_positiontitlemapping",
                "delete_positiontitlemapping",
            )
        )
        self.client = APIClient()
        response = self.client.post(
            LOGIN_URL,
            {"username": self.user.username, "password": "secret123"},
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {response.data['access']}"
        )

    def tearDown(self):
        set_selected_company(None)
        super().tearDown()

    def _other_position(self, name="Other Seat"):
        position = JobPosition.objects.create(
            job_position=name, department_id=self.department
        )
        position.company_id.set([self.company.id])
        return position

    def test_create_group_under_inactive_section_returns_400(self):
        archive(self.section)
        response = self.client.post(
            GROUP_LIST,
            {
                "name": "Data",
                "section_id": self.section.id,
                "company_id": [self.company.id],
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400, response.data)
        self.assertIn("section_id", response.data)
        self.assertFalse(Group.objects.filter(name="Data").exists())

    def test_update_group_preserving_inactive_section_returns_200(self):
        archive(self.section)
        response = self.client.patch(
            f"{GROUP_LIST}{self.group.id}/",
            {"name": "Backend Renamed"},
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.group.refresh_from_db()
        self.assertEqual(self.group.name, "Backend Renamed")
        self.assertEqual(self.group.section_id, self.section)

    def test_create_job_title_under_inactive_group_returns_400(self):
        archive(self.group)
        response = self.client.post(
            JOB_TITLE_LIST,
            {
                "name": "Data Engineer",
                "group_id": self.group.id,
                "company_id": [self.company.id],
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400, response.data)
        self.assertIn("group_id", response.data)
        self.assertFalse(JobTitle.objects.filter(name="Data Engineer").exists())

    def test_mapping_to_inactive_title_is_400_but_existing_mapping_survives(self):
        mapping = save_position_title_mapping(
            PositionTitleMapping(
                job_position=self.position, job_title=self.title
            )
        )
        archive(self.title)
        other_position = self._other_position()

        response = self.client.post(
            MAPPING_LIST,
            {
                "job_position": other_position.id,
                "job_title": self.title.id,
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400, response.data)
        self.assertIn("job_title", response.data)

        # The historical mapping is still readable and deletable.
        response = self.client.get(f"{MAPPING_LIST}{mapping.id}/")
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["job_title"], self.title.id)

        response = self.client.delete(f"{MAPPING_LIST}{mapping.id}/")
        self.assertEqual(response.status_code, 204)
        self.assertFalse(
            PositionTitleMapping.objects.filter(pk=mapping.pk).exists()
        )
        self.assertTrue(JobPosition.objects.filter(pk=self.position.pk).exists())
        self.assertTrue(JobTitle.objects.filter(pk=self.title.pk).exists())

    def test_repoint_inactive_title_mapping_returns_400(self):
        mapping = save_position_title_mapping(
            PositionTitleMapping(
                job_position=self.position, job_title=self.title
            )
        )
        archive(self.title)
        other_position = self._other_position()

        response = self.client.patch(
            f"{MAPPING_LIST}{mapping.id}/",
            {"job_position": other_position.id},
            format="json",
        )
        self.assertEqual(response.status_code, 400, response.data)
        self.assertIn("job_title", response.data)
        mapping.refresh_from_db()
        self.assertEqual(mapping.job_position_id, self.position.pk)

    def test_change_mapping_to_active_title_returns_200(self):
        mapping = save_position_title_mapping(
            PositionTitleMapping(
                job_position=self.position, job_title=self.title
            )
        )
        archive(self.title)
        active_title = save_job_title(
            JobTitle(name="Engineer Active", group_id=self.group),
            company_ids=[self.company.id],
        )

        response = self.client.patch(
            f"{MAPPING_LIST}{mapping.id}/",
            {"job_title": active_title.id},
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.data)
        mapping.refresh_from_db()
        self.assertEqual(mapping.job_title, active_title)
