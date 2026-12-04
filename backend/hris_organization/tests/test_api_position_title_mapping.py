"""API boundary tests for PositionTitleMapping (Phase 3B Feature 4)."""

from django.contrib.auth.models import Permission
from django.test import TestCase
from rest_framework.test import APIClient

from base.models import Department, JobPosition
from horilla.horilla_middlewares import set_selected_company
from horilla.testkit import make_company, make_employee, make_user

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

MAPPING_LIST = "/api/v1/organization/position-title-mappings/"
LOGIN_URL = "/api/v1/auth/login/"


def org_permissions(*codenames):
    return list(
        Permission.objects.filter(
            content_type__app_label="hris_organization",
            codename__in=codenames,
        )
    )


class PositionTitleMappingAPITestCase(TestCase):
    def setUp(self):
        set_selected_company(None)
        self.company_a = make_company("Mapping API A")
        self.company_b = make_company("Mapping API B", hq=False)
        self.company_c = make_company("Mapping API C", hq=False)

        self.department = Department.objects.create(department="Engineering")
        self.department.company_id.set([self.company_a, self.company_b])

        self.section_a = save_section(
            Section(name="Platform A", department_id=self.department),
            company_ids=[self.company_a.id],
        )
        self.section_b = save_section(
            Section(name="Platform B", department_id=self.department),
            company_ids=[self.company_b.id],
        )
        self.group_a = save_group(
            Group(name="Backend A", section_id=self.section_a),
            company_ids=[self.company_a.id],
        )
        self.group_b = save_group(
            Group(name="Backend B", section_id=self.section_b),
            company_ids=[self.company_b.id],
        )
        self.title_a = save_job_title(
            JobTitle(name="Engineer A", group_id=self.group_a),
            company_ids=[self.company_a.id],
        )
        self.title_a2 = save_job_title(
            JobTitle(name="Lead A", group_id=self.group_a),
            company_ids=[self.company_a.id],
        )
        self.title_b = save_job_title(
            JobTitle(name="Engineer B", group_id=self.group_b),
            company_ids=[self.company_b.id],
        )

        self.position_a = JobPosition.objects.create(
            job_position="Seat A", department_id=self.department
        )
        self.position_a.company_id.set([self.company_a.id])
        self.position_a2 = JobPosition.objects.create(
            job_position="Seat A2", department_id=self.department
        )
        self.position_a2.company_id.set([self.company_a.id])
        self.position_b = JobPosition.objects.create(
            job_position="Seat B", department_id=self.department
        )
        self.position_b.company_id.set([self.company_b.id])

        self.mapping_a = save_position_title_mapping(
            PositionTitleMapping(
                job_position=self.position_a, job_title=self.title_a
            )
        )
        self.mapping_b = save_position_title_mapping(
            PositionTitleMapping(
                job_position=self.position_b, job_title=self.title_b
            )
        )

        self.user = make_user("mapping-api-user", password="secret123")
        make_employee(
            company=self.company_a,
            email="mapping-api-user@test.horilla",
            user=self.user,
        )
        self.user_b = make_user("mapping-api-user-b", password="secret123")
        make_employee(
            company=self.company_b,
            email="mapping-api-user-b@test.horilla",
            user=self.user_b,
        )
        self.stranger = make_user("mapping-api-stranger", password="secret123")
        make_employee(
            company=self.company_a,
            email="mapping-api-stranger@test.horilla",
            user=self.stranger,
        )

        self.client = self.login_client(self.user)
        self.client_b = self.login_client(self.user_b)
        self.stranger_client = self.login_client(self.stranger)

    def tearDown(self):
        set_selected_company(None)
        super().tearDown()

    def login_client(self, user):
        client = APIClient()
        response = client.post(
            LOGIN_URL,
            {"username": user.username, "password": "secret123"},
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.data)
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['access']}")
        return client

    def grant_all(self, user=None):
        user = user or self.user
        user.user_permissions.add(
            *org_permissions(
                "view_positiontitlemapping",
                "add_positiontitlemapping",
                "change_positiontitlemapping",
                "delete_positiontitlemapping",
            )
        )

    def test_unauthenticated_and_permissionless_users_are_refused(self):
        response = APIClient().get(MAPPING_LIST)
        self.assertIn(response.status_code, (401, 403))

        response = self.stranger_client.get(MAPPING_LIST)
        self.assertEqual(response.status_code, 401)

    def test_list_and_detail_are_company_scoped(self):
        self.grant_all()
        self.grant_all(self.user_b)

        response = self.client.get(MAPPING_LIST)
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["id"], self.mapping_a.id)
        self.assertEqual(
            response.data["results"][0]["job_position"], self.position_a.id
        )

        response = self.client_b.get(MAPPING_LIST)
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["results"][0]["id"], self.mapping_b.id)

        response = self.client_b.get(f"{MAPPING_LIST}{self.mapping_a.id}/")
        self.assertEqual(response.status_code, 404)

    def test_create_mapping_through_the_service(self):
        self.grant_all()

        response = self.client.post(
            MAPPING_LIST,
            {
                "job_position": self.position_a2.id,
                "job_title": self.title_a2.id,
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["job_position"], self.position_a2.id)
        self.assertEqual(response.data["job_title"], self.title_a2.id)
        self.assertEqual(response.data["mapped_by"], self.user.id)

        self.position_a2.refresh_from_db()
        self.assertEqual(self.position_a2.job_position, "Seat A2")
        self.assertTrue(
            PositionTitleMapping.objects.filter(
                job_position=self.position_a2, job_title=self.title_a2
            ).exists()
        )

    def test_second_mapping_for_same_position_is_refused(self):
        self.grant_all()

        response = self.client.post(
            MAPPING_LIST,
            {
                "job_position": self.position_a.id,
                "job_title": self.title_a2.id,
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400, response.data)
        self.assertEqual(
            PositionTitleMapping.objects.filter(
                job_position=self.position_a
            ).count(),
            1,
        )

    def test_department_mismatch_is_refused(self):
        self.grant_all()
        other_department = Department.objects.create(department="Finance")
        other_department.company_id.set([self.company_a])
        other_position = JobPosition.objects.create(
            job_position="Finance Seat", department_id=other_department
        )
        other_position.company_id.set([self.company_a])

        response = self.client.post(
            MAPPING_LIST,
            {
                "job_position": other_position.id,
                "job_title": self.title_a2.id,
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400, response.data)
        self.assertIn("job_title", response.data)

    def test_title_scope_outside_position_is_refused(self):
        self.grant_all()
        # Widen the hierarchy so the title genuinely spans both companies.
        self.section_a.company_id.set([self.company_a.id, self.company_b.id])
        self.group_a.company_id.set([self.company_a.id, self.company_b.id])
        wide_title = save_job_title(
            JobTitle(name="Wide A", group_id=self.group_a),
            company_ids=[self.company_a.id, self.company_b.id],
        )

        response = self.client.post(
            MAPPING_LIST,
            {
                "job_position": self.position_a2.id,
                "job_title": wide_title.id,
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400, response.data)
        self.assertIn("job_title", response.data)
        self.assertFalse(
            PositionTitleMapping.objects.filter(
                job_position=self.position_a2
            ).exists()
        )

    def test_writes_cannot_cross_the_selected_company(self):
        self.grant_all()

        response = self.client.post(
            MAPPING_LIST,
            {
                "job_position": self.position_b.id,
                "job_title": self.title_b.id,
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400, response.data)
        self.assertEqual(
            PositionTitleMapping.objects.filter(job_position=self.position_b).count(),
            1,
        )

    def test_update_replaces_the_job_title(self):
        self.grant_all()

        response = self.client.patch(
            f"{MAPPING_LIST}{self.mapping_a.id}/",
            {"job_title": self.title_a2.id},
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.mapping_a.refresh_from_db()
        self.assertEqual(self.mapping_a.job_title, self.title_a2)
        self.assertEqual(self.mapping_a.mapped_by, self.user)

    def test_delete_removes_only_the_mapping(self):
        self.grant_all()

        response = self.client.delete(f"{MAPPING_LIST}{self.mapping_a.id}/")
        self.assertEqual(response.status_code, 204)
        self.assertFalse(
            PositionTitleMapping.objects.filter(pk=self.mapping_a.pk).exists()
        )
        self.assertTrue(JobPosition.objects.filter(pk=self.position_a.pk).exists())
        self.assertTrue(JobTitle.objects.filter(pk=self.title_a.pk).exists())

    def test_search_and_filters(self):
        self.grant_all()

        response = self.client.get(MAPPING_LIST, {"search": "Seat A"})
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["id"], self.mapping_a.id)

        response = self.client.get(
            MAPPING_LIST, {"department_id": self.department.id}
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["count"], 1)

        response = self.client.get(
            MAPPING_LIST, {"company_id": self.company_a.id}
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["count"], 1)

        response = self.client.get(
            MAPPING_LIST, {"job_position": self.position_a2.id}
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["count"], 0)
