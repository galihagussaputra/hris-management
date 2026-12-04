"""Cross-feature integration checks for the Phase 3B organization layer."""

from __future__ import annotations

from django.contrib.auth.models import Permission
from django.test import TestCase
from rest_framework.test import APIClient

from base.models import Department, JobPosition
from employee.models import EmployeeWorkInformation
from horilla.horilla_middlewares import set_selected_company
from horilla.testkit import make_company, make_employee, make_user

from hris_organization.models import Group, JobTitle, PositionTitleMapping, Section
from hris_organization.services import (
    save_group,
    save_job_title,
    save_position_title_mapping,
    save_section,
)

JOB_POSITION_API = "/api/v1/base/job-positions/"
JOB_TITLE_API = "/api/v1/organization/job-titles/"
LOGIN_URL = "/api/v1/auth/login/"


def permission(codename: str, app_label: str) -> Permission:
    return Permission.objects.get(
        content_type__app_label=app_label, codename=codename
    )


class OrganizationCrossFeatureTests(TestCase):
    def setUp(self):
        set_selected_company(None)
        self.company = make_company("Org Integration Ltd")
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
            job_position="Senior Seat", department_id=self.department
        )
        self.position.company_id.set([self.company])
        self.unmapped_position = JobPosition.objects.create(
            job_position="Unmapped Seat", department_id=self.department
        )
        self.unmapped_position.company_id.set([self.company])

        self.mapping = save_position_title_mapping(
            PositionTitleMapping(
                job_position=self.position, job_title=self.title
            )
        )

        self.user = make_user("org-integration-user", password="secret123")
        make_employee(
            company=self.company,
            email="org-integration-user@test.horilla",
            user=self.user,
            department=self.department,
        )

    def tearDown(self):
        set_selected_company(None)
        super().tearDown()

    def _login_client(self):
        client = APIClient()
        response = client.post(
            LOGIN_URL,
            {"username": self.user.username, "password": "secret123"},
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.data)
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['access']}")
        return client

    def test_mapping_is_reachable_from_both_sides(self):
        self.assertEqual(self.position.hris_title_mapping, self.mapping)
        self.assertEqual(
            list(self.title.position_mappings.values_list("pk", flat=True)),
            [self.mapping.pk],
        )
        self.assertEqual(self.mapping.department_name(), self.department.department)
        self.assertEqual(self.mapping.company_names(), self.company.company)

    def test_mapping_lifecycle_never_mutates_the_upstream_position(self):
        before = {
            "job_position": self.position.job_position,
            "department_id": self.position.department_id_id,
            "headcount": self.position.headcount,
        }

        self.mapping.delete()
        self.position.refresh_from_db()

        self.assertEqual(
            {
                "job_position": self.position.job_position,
                "department_id": self.position.department_id_id,
                "headcount": self.position.headcount,
            },
            before,
        )
        self.assertTrue(JobPosition.objects.filter(pk=self.position.pk).exists())
        self.assertTrue(JobTitle.objects.filter(pk=self.title.pk).exists())

    def test_archiving_a_job_title_keeps_the_mapping_and_position(self):
        self.title.is_active = False
        self.title.save(update_fields=["is_active"])

        self.assertTrue(
            PositionTitleMapping.objects.filter(pk=self.mapping.pk).exists()
        )
        self.assertTrue(JobPosition.objects.filter(pk=self.position.pk).exists())

    def test_employee_work_information_can_reference_the_mapped_position(self):
        work_info = EmployeeWorkInformation.objects.get(
            employee_id__employee_user_id=self.user
        )
        work_info.job_position_id = self.position
        work_info.save()

        work_info.refresh_from_db()
        self.assertEqual(work_info.job_position_id, self.position)
        self.assertTrue(
            PositionTitleMapping.objects.filter(
                job_position=work_info.job_position_id
            ).exists()
        )

    def test_upstream_job_position_api_payload_is_unchanged_by_mapping(self):
        self.user.user_permissions.add(
            permission("view_jobposition", "base"),
            permission("view_jobtitle", "hris_organization"),
            permission("delete_jobtitle", "hris_organization"),
        )
        client = self._login_client()

        expected = client.get(
            f"{JOB_POSITION_API}{self.unmapped_position.pk}/"
        )
        self.assertEqual(expected.status_code, 200, expected.data)

        save_position_title_mapping(
            PositionTitleMapping(
                job_position=self.unmapped_position, job_title=self.title
            )
        )

        actual = client.get(f"{JOB_POSITION_API}{self.unmapped_position.pk}/")
        self.assertEqual(actual.status_code, 200, actual.data)
        self.assertEqual(actual.data, expected.data)
        self.assertNotIn("hris_title_mapping", actual.data)
        self.assertNotIn("job_title", actual.data)

    def test_archiving_title_through_the_api_leaves_the_mapping_intact(self):
        self.user.user_permissions.add(
            permission("view_jobtitle", "hris_organization"),
            permission("delete_jobtitle", "hris_organization"),
        )
        client = self._login_client()

        response = client.delete(f"{JOB_TITLE_API}{self.title.pk}/")
        self.assertEqual(response.status_code, 200, response.data)

        self.title.refresh_from_db()
        self.assertFalse(self.title.is_active)
        self.assertTrue(
            PositionTitleMapping.objects.filter(pk=self.mapping.pk).exists()
        )
        self.assertTrue(JobPosition.objects.filter(pk=self.position.pk).exists())
