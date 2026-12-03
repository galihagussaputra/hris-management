"""API boundary tests for JobLevel and Grade (Phase 3B Feature 3)."""

from django.contrib.auth.models import Permission
from django.test import TestCase
from rest_framework.test import APIClient

from horilla.horilla_middlewares import set_selected_company
from horilla.testkit import make_company, make_employee, make_user

from hris_organization.models import Grade, JobLevel
from hris_organization.services import save_grade, save_job_level

JOB_LEVEL_LIST = "/api/v1/organization/job-levels/"
GRADE_LIST = "/api/v1/organization/grades/"
LOGIN_URL = "/api/v1/auth/login/"


def org_permissions(*codenames):
    return list(
        Permission.objects.filter(
            content_type__app_label="hris_organization",
            codename__in=codenames,
        )
    )


class TaxonomyAPITestCaseMixin:
    """Shared coverage for the independent taxonomy endpoints."""

    list_url = None
    model = None
    save_service = None
    permission_model = None

    def setUp(self):
        set_selected_company(None)
        self.company_a = make_company(f"{self.permission_model} API A")
        self.company_b = make_company(f"{self.permission_model} API B", hq=False)
        self.company_c = make_company(f"{self.permission_model} API C", hq=False)

        self.record_a = self.save_service(
            self.model(name="Senior", code="L3"),
            company_ids=[self.company_a.id],
        )
        self.record_b = self.save_service(
            self.model(name="Senior", code="L3"),
            company_ids=[self.company_b.id],
        )

        self.user = make_user(f"{self.permission_model}-api-user", password="secret123")
        make_employee(
            company=self.company_a,
            email=f"{self.permission_model}-api-user@test.horilla",
            user=self.user,
        )
        self.user_b = make_user(
            f"{self.permission_model}-api-user-b", password="secret123"
        )
        make_employee(
            company=self.company_b,
            email=f"{self.permission_model}-api-user-b@test.horilla",
            user=self.user_b,
        )
        self.stranger = make_user(
            f"{self.permission_model}-api-stranger", password="secret123"
        )
        make_employee(
            company=self.company_a,
            email=f"{self.permission_model}-api-stranger@test.horilla",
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
                f"view_{self.permission_model}",
                f"add_{self.permission_model}",
                f"change_{self.permission_model}",
                f"delete_{self.permission_model}",
            )
        )

    def test_unauthenticated_and_permissionless_users_are_refused(self):
        response = APIClient().get(self.list_url)
        self.assertIn(response.status_code, (401, 403))

        response = self.stranger_client.get(self.list_url)
        self.assertEqual(response.status_code, 401)

    def test_list_and_detail_are_company_scoped(self):
        self.grant_all()
        self.grant_all(self.user_b)

        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["id"], self.record_a.id)

        response = self.client_b.get(self.list_url)
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["results"][0]["id"], self.record_b.id)

        response = self.client_b.get(f"{self.list_url}{self.record_a.id}/")
        self.assertEqual(response.status_code, 404)

    def test_create_rejects_companies_outside_selected_company(self):
        self.grant_all()

        response = self.client.post(
            self.list_url,
            {
                "name": "Cross Scope",
                "company_id": [self.company_b.id],
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400, response.data)
        self.assertFalse(self.model.objects.filter(name="Cross Scope").exists())

    def test_create_update_and_uniqueness(self):
        self.grant_all()

        response = self.client.post(
            self.list_url,
            {
                "name": "Lead",
                "code": "L4",
                "company_id": [self.company_a.id],
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.data)
        record = self.model.objects.get(pk=response.data["id"])
        self.assertEqual(
            set(record.company_id.values_list("id", flat=True)),
            {self.company_a.id},
        )

        response = self.client.patch(
            f"{self.list_url}{record.id}/",
            {"name": "Staff"},
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.data)
        record.refresh_from_db()
        self.assertEqual(record.name, "Staff")

        response = self.client.post(
            self.list_url,
            {
                "name": "Staff",
                "company_id": [self.company_a.id],
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400, response.data)
        self.assertIn("name", response.data)

        response = self.client.post(
            self.list_url,
            {
                "name": "Staff",
                "company_id": [self.company_b.id],
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400, response.data)

    def test_duplicate_name_within_company_is_refused(self):
        # The record already exists in company B; creating the same name in
        # company B through the API must be refused for the B-scoped caller.
        self.grant_all(self.user_b)

        response = self.client_b.post(
            self.list_url,
            {
                "name": "Senior",
                "code": "L3",
                "company_id": [self.company_b.id],
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400, response.data)
        self.assertEqual(self.model.objects.filter(name="Senior").count(), 2)

    def test_delete_archives_and_can_be_restored(self):
        self.grant_all()

        response = self.client.delete(f"{self.list_url}{self.record_a.id}/")
        self.assertEqual(response.status_code, 200, response.data)
        self.record_a.refresh_from_db()
        self.assertFalse(self.record_a.is_active)

        response = self.client.get(self.list_url)
        self.assertEqual(response.data["count"], 0)
        response = self.client.get(self.list_url, {"is_active": "false"})
        self.assertEqual(response.data["count"], 1)

        response = self.client.patch(
            f"{self.list_url}{self.record_a.id}/",
            {"is_active": True},
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.record_a.refresh_from_db()
        self.assertTrue(self.record_a.is_active)

    def test_validation_errors_are_400_with_field_details(self):
        self.grant_all()

        response = self.client.post(
            self.list_url,
            {
                "name": "   ",
                "company_id": [self.company_a.id],
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400, response.data)
        self.assertIn("name", response.data)

        response = self.client.post(
            self.list_url,
            {
                "name": "Missing Scope",
                "company_id": [],
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400, response.data)
        self.assertIn("company_id", response.data)

    def test_search_and_company_filter(self):
        self.grant_all()

        response = self.client.get(self.list_url, {"search": "L3"})
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["count"], 1)

        response = self.client.get(
            self.list_url, {"company_id": self.company_a.id}
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["count"], 1)


class JobLevelAPITestCase(TaxonomyAPITestCaseMixin, TestCase):
    list_url = JOB_LEVEL_LIST
    model = JobLevel
    save_service = staticmethod(save_job_level)
    permission_model = "joblevel"


class GradeAPITestCase(TaxonomyAPITestCaseMixin, TestCase):
    list_url = GRADE_LIST
    model = Grade
    save_service = staticmethod(save_grade)
    permission_model = "grade"
