"""API boundary tests for Section and Group (Phase 3B Feature 1)."""

from django.contrib.auth.models import Permission
from django.test import TestCase
from rest_framework.test import APIClient

from base.models import Department
from horilla.horilla_middlewares import set_selected_company
from horilla.testkit import make_company, make_employee, make_user

from hris_organization.models import Group, Section
from hris_organization.services import save_group, save_section

SECTION_LIST = "/api/v1/organization/sections/"
GROUP_LIST = "/api/v1/organization/groups/"
LOGIN_URL = "/api/v1/auth/login/"


def org_permissions(*codenames):
    return list(
        Permission.objects.filter(
            content_type__app_label="hris_organization",
            codename__in=codenames,
        )
    )


class OrganizationAPITestCase(TestCase):
    def setUp(self):
        set_selected_company(None)
        self.company_a = make_company("Org API A")
        self.company_b = make_company("Org API B", hq=False)
        self.company_c = make_company("Org API C", hq=False)

        self.department = Department.objects.create(department="Engineering")
        self.department.company_id.set([self.company_a, self.company_b])

        self.section_a = save_section(
            Section(name="Platform A", code="PLAT-A", department_id=self.department),
            company_ids=[self.company_a.id],
        )
        self.section_b = save_section(
            Section(name="Platform B", code="PLAT-B", department_id=self.department),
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

        self.user = make_user("org-api-user", password="secret123")
        make_employee(
            company=self.company_a,
            email="org-api-user@test.horilla",
            user=self.user,
        )
        self.user_b = make_user("org-api-user-b", password="secret123")
        make_employee(
            company=self.company_b,
            email="org-api-user-b@test.horilla",
            user=self.user_b,
        )
        self.stranger = make_user("org-api-stranger", password="secret123")
        make_employee(
            company=self.company_a,
            email="org-api-stranger@test.horilla",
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

    def grant_all(self, model, user=None):
        user = user or self.user
        user.user_permissions.add(
            *org_permissions(
                f"view_{model}",
                f"add_{model}",
                f"change_{model}",
                f"delete_{model}",
            )
        )

    def test_unauthenticated_and_permissionless_users_are_refused(self):
        response = APIClient().get(SECTION_LIST)
        self.assertIn(response.status_code, (401, 403))

        response = self.stranger_client.get(SECTION_LIST)
        self.assertEqual(response.status_code, 401)

    def test_section_list_and_detail_are_company_scoped(self):
        self.grant_all("section")
        self.grant_all("section", self.user_b)

        response = self.client.get(SECTION_LIST)
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["id"], self.section_a.id)

        response = self.client_b.get(SECTION_LIST)
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["id"], self.section_b.id)

        response = self.client_b.get(f"{SECTION_LIST}{self.section_a.id}/")
        self.assertEqual(response.status_code, 404)

    def test_group_list_is_scoped_and_filterable_by_section(self):
        self.grant_all("group")

        response = self.client.get(GROUP_LIST)
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["id"], self.group_a.id)

        response = self.client.get(
            GROUP_LIST, {"section_id": self.section_b.id}
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["count"], 0)

    def test_create_section_validates_parent_and_company_scope(self):
        self.grant_all("section")

        response = self.client.post(
            SECTION_LIST,
            {
                "name": "Data",
                "code": "DATA",
                "department_id": self.department.id,
                "company_id": [self.company_a.id],
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.data)
        section = Section.objects.get(pk=response.data["id"])
        self.assertEqual(
            set(section.company_id.values_list("id", flat=True)),
            {self.company_a.id},
        )

        response = self.client.post(
            SECTION_LIST,
            {
                "name": "Outside Scope",
                "department_id": self.department.id,
                "company_id": [self.company_c.id],
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400, response.data)
        self.assertFalse(Section.objects.filter(name="Outside Scope").exists())

    def test_writes_cannot_cross_the_selected_company(self):
        self.grant_all("section")

        # B is a valid parent-company scope but the caller is scoped to A.
        response = self.client.post(
            SECTION_LIST,
            {
                "name": "Cross Scope",
                "department_id": self.department.id,
                "company_id": [self.company_b.id],
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400, response.data)
        self.assertIn("company_id", response.data)
        self.assertFalse(Section.objects.filter(name="Cross Scope").exists())

        response = self.client.patch(
            f"{SECTION_LIST}{self.section_a.id}/",
            {"company_id": [self.company_b.id]},
            format="json",
        )
        self.assertEqual(response.status_code, 400, response.data)
        self.section_a.refresh_from_db()
        self.assertEqual(
            set(self.section_a.company_id.values_list("id", flat=True)),
            {self.company_a.id},
        )

    def test_create_group_requires_company_subset_of_section(self):
        self.grant_all("group")

        response = self.client.post(
            GROUP_LIST,
            {
                "name": "Outside Group",
                "section_id": self.section_a.id,
                "company_id": [self.company_b.id],
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400, response.data)
        self.assertFalse(Group.objects.filter(name="Outside Group").exists())

        response = self.client.post(
            GROUP_LIST,
            {
                "name": "Data Group",
                "section_id": self.section_a.id,
                "company_id": [self.company_a.id],
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["company_id"], [self.company_a.id])

    def test_patch_revalidates_scope_and_preserves_original_on_failure(self):
        self.grant_all("section")

        response = self.client.patch(
            f"{SECTION_LIST}{self.section_a.id}/",
            {"company_id": [self.company_c.id]},
            format="json",
        )
        self.assertEqual(response.status_code, 400, response.data)
        self.section_a.refresh_from_db()
        self.assertEqual(
            set(self.section_a.company_id.values_list("id", flat=True)),
            {self.company_a.id},
        )

    def test_delete_archives_and_can_be_restored(self):
        self.grant_all("section")

        response = self.client.delete(f"{SECTION_LIST}{self.section_a.id}/")
        self.assertEqual(response.status_code, 200, response.data)
        self.section_a.refresh_from_db()
        self.assertFalse(self.section_a.is_active)
        self.assertTrue(Section.objects.filter(pk=self.section_a.pk).exists())

        response = self.client.get(SECTION_LIST)
        self.assertEqual(response.data["count"], 0)
        response = self.client.get(SECTION_LIST, {"is_active": "false"})
        self.assertEqual(response.data["count"], 1)

        response = self.client.patch(
            f"{SECTION_LIST}{self.section_a.id}/",
            {"is_active": True},
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.section_a.refresh_from_db()
        self.assertTrue(self.section_a.is_active)

    def test_search_filter_and_pagination(self):
        self.grant_all("section")
        for index in range(25):
            save_section(
                Section(
                    name=f"Operations {index:02d}",
                    code=f"OPS-{index:02d}",
                    department_id=self.department,
                ),
                company_ids=[self.company_a.id],
            )

        response = self.client.get(SECTION_LIST, {"search": "Operations"})
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["count"], 25)

        response = self.client.get(
            SECTION_LIST, {"department_id": self.department.id, "search": "Platform"}
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["count"], 1)

        response = self.client.get(SECTION_LIST, {"page_size": 5})
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(len(response.data["results"]), 5)

    def test_validation_errors_are_400_with_field_details(self):
        self.grant_all("section")

        response = self.client.post(
            SECTION_LIST,
            {
                "name": "   ",
                "department_id": self.department.id,
                "company_id": [self.company_a.id],
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400, response.data)
        self.assertIn("name", response.data)

        response = self.client.post(
            SECTION_LIST,
            {
                "name": "Missing Scope",
                "department_id": self.department.id,
                "company_id": [],
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400, response.data)
        self.assertIn("company_id", response.data)
