"""API boundary tests for JobTitle (Phase 3B Feature 2)."""

from django.contrib.auth.models import Permission
from django.test import TestCase
from rest_framework.test import APIClient

from base.models import Department
from horilla.horilla_middlewares import set_selected_company
from horilla.testkit import make_company, make_employee, make_user

from hris_organization.models import Group, JobTitle, Section
from hris_organization.services import save_group, save_job_title, save_section

JOB_TITLE_LIST = "/api/v1/organization/job-titles/"
LOGIN_URL = "/api/v1/auth/login/"


def org_permissions(*codenames):
    return list(
        Permission.objects.filter(
            content_type__app_label="hris_organization",
            codename__in=codenames,
        )
    )


class JobTitleAPITestCase(TestCase):
    def setUp(self):
        set_selected_company(None)
        self.company_a = make_company("JobTitle API A")
        self.company_b = make_company("JobTitle API B", hq=False)
        self.company_c = make_company("JobTitle API C", hq=False)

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
            JobTitle(name="Engineer A", code="ENG-A", group_id=self.group_a),
            company_ids=[self.company_a.id],
        )
        self.title_b = save_job_title(
            JobTitle(name="Engineer B", code="ENG-B", group_id=self.group_b),
            company_ids=[self.company_b.id],
        )

        self.user = make_user("jobtitle-api-user", password="secret123")
        make_employee(
            company=self.company_a,
            email="jobtitle-api-user@test.horilla",
            user=self.user,
        )
        self.user_b = make_user("jobtitle-api-user-b", password="secret123")
        make_employee(
            company=self.company_b,
            email="jobtitle-api-user-b@test.horilla",
            user=self.user_b,
        )
        self.stranger = make_user("jobtitle-api-stranger", password="secret123")
        make_employee(
            company=self.company_a,
            email="jobtitle-api-stranger@test.horilla",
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
        client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {response.data['access']}"
        )
        return client

    def grant_all(self, user=None):
        user = user or self.user
        user.user_permissions.add(
            *org_permissions(
                "view_jobtitle",
                "add_jobtitle",
                "change_jobtitle",
                "delete_jobtitle",
            )
        )

    def test_unauthenticated_and_permissionless_users_are_refused(self):
        response = APIClient().get(JOB_TITLE_LIST)
        self.assertIn(response.status_code, (401, 403))

        response = self.stranger_client.get(JOB_TITLE_LIST)
        self.assertEqual(response.status_code, 401)

    def test_list_and_detail_are_company_scoped(self):
        self.grant_all()
        self.grant_all(self.user_b)

        response = self.client.get(JOB_TITLE_LIST)
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["id"], self.title_a.id)
        self.assertEqual(response.data["results"][0]["section_id"], self.section_a.id)
        self.assertEqual(
            response.data["results"][0]["department_id"], self.department.id
        )

        response = self.client_b.get(JOB_TITLE_LIST)
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["results"][0]["id"], self.title_b.id)

        response = self.client_b.get(f"{JOB_TITLE_LIST}{self.title_a.id}/")
        self.assertEqual(response.status_code, 404)

    def test_list_is_filterable_by_group_section_and_department(self):
        self.grant_all()

        response = self.client.get(
            JOB_TITLE_LIST, {"group_id": self.group_a.id}
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["count"], 1)

        response = self.client.get(
            JOB_TITLE_LIST, {"section_id": self.section_a.id}
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["count"], 1)

        response = self.client.get(
            JOB_TITLE_LIST, {"department_id": self.department.id}
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["count"], 1)

        response = self.client.get(
            JOB_TITLE_LIST, {"section_id": self.section_b.id}
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["count"], 0)

    def test_search_across_hierarchy(self):
        self.grant_all()

        response = self.client.get(JOB_TITLE_LIST, {"search": "Backend A"})
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["id"], self.title_a.id)

        response = self.client.get(JOB_TITLE_LIST, {"search": "Platform A"})
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["count"], 1)

    def test_create_requires_company_subset_of_group(self):
        self.grant_all()

        response = self.client.post(
            JOB_TITLE_LIST,
            {
                "name": "Outside Title",
                "group_id": self.group_a.id,
                "company_id": [self.company_b.id],
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400, response.data)
        self.assertFalse(JobTitle.objects.filter(name="Outside Title").exists())

        response = self.client.post(
            JOB_TITLE_LIST,
            {
                "name": "Data Engineer",
                "code": "DATA-ENG",
                "group_id": self.group_a.id,
                "company_id": [self.company_a.id],
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["group_id"], self.group_a.id)
        self.assertEqual(response.data["company_id"], [self.company_a.id])

    def test_writes_cannot_cross_the_selected_company(self):
        self.grant_all()

        response = self.client.post(
            JOB_TITLE_LIST,
            {
                "name": "Cross Scope",
                "group_id": self.group_b.id,
                "company_id": [self.company_b.id],
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400, response.data)
        self.assertFalse(JobTitle.objects.filter(name="Cross Scope").exists())

        response = self.client.patch(
            f"{JOB_TITLE_LIST}{self.title_a.id}/",
            {"company_id": [self.company_b.id]},
            format="json",
        )
        self.assertEqual(response.status_code, 400, response.data)
        self.title_a.refresh_from_db()
        self.assertEqual(
            set(self.title_a.company_id.values_list("id", flat=True)),
            {self.company_a.id},
        )

    def test_delete_archives_and_can_be_restored(self):
        self.grant_all()

        response = self.client.delete(f"{JOB_TITLE_LIST}{self.title_a.id}/")
        self.assertEqual(response.status_code, 200, response.data)
        self.title_a.refresh_from_db()
        self.assertFalse(self.title_a.is_active)
        self.assertTrue(JobTitle.objects.filter(pk=self.title_a.pk).exists())

        response = self.client.get(JOB_TITLE_LIST)
        self.assertEqual(response.data["count"], 0)
        response = self.client.get(JOB_TITLE_LIST, {"is_active": "false"})
        self.assertEqual(response.data["count"], 1)

        response = self.client.patch(
            f"{JOB_TITLE_LIST}{self.title_a.id}/",
            {"is_active": True},
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.title_a.refresh_from_db()
        self.assertTrue(self.title_a.is_active)

    def test_validation_errors_are_400_with_field_details(self):
        self.grant_all()

        response = self.client.post(
            JOB_TITLE_LIST,
            {
                "name": "   ",
                "group_id": self.group_a.id,
                "company_id": [self.company_a.id],
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400, response.data)
        self.assertIn("name", response.data)

        response = self.client.post(
            JOB_TITLE_LIST,
            {
                "name": "Missing Scope",
                "group_id": self.group_a.id,
                "company_id": [],
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400, response.data)
        self.assertIn("company_id", response.data)
