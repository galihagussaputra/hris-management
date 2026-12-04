"""Feature A — immutable employee identity tests."""

from django.core.exceptions import ValidationError
from django.test import TestCase
from rest_framework.test import APIClient

from horilla.horilla_middlewares import set_selected_company
from horilla.testkit import make_company, make_employee, make_user

from hris_employee.models import EmployeeIdentity, build_employee_code
from hris_employee.services import ensure_employee_identity


class EmployeeIdentityModelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.company = make_company("Identity Co")

    def test_employee_save_provisions_identity(self):
        employee = make_employee(
            company=self.company, email="identity-1@test.horilla"
        )
        identity = EmployeeIdentity.objects.get(employee=employee)
        self.assertEqual(identity.employee_code, build_employee_code(employee.pk))
        self.assertTrue(identity.employee_code.startswith("EMP-"))

    def test_ensure_is_idempotent(self):
        employee = make_employee(
            company=self.company, email="identity-2@test.horilla"
        )
        first = ensure_employee_identity(employee)
        second = ensure_employee_identity(employee)
        self.assertEqual(first.pk, second.pk)
        self.assertEqual(EmployeeIdentity.objects.filter(employee=employee).count(), 1)

    def test_code_cannot_change(self):
        employee = make_employee(
            company=self.company, email="identity-3@test.horilla"
        )
        identity = ensure_employee_identity(employee)
        identity.employee_code = "EMP-999999"
        with self.assertRaises(ValidationError):
            identity.save()
        identity.refresh_from_db()
        self.assertEqual(identity.employee_code, build_employee_code(employee.pk))

    def test_identity_cannot_be_relinked(self):
        first = make_employee(company=self.company, email="identity-4@test.horilla")
        second = make_employee(company=self.company, email="identity-5@test.horilla")
        identity = ensure_employee_identity(first)
        identity.employee = second
        with self.assertRaises(ValidationError):
            identity.save()

    def test_badge_id_is_not_touched(self):
        employee = make_employee(
            company=self.company,
            email="identity-6@test.horilla",
        )
        employee.badge_id = "PEP0042"
        employee.save()
        self.assertEqual(
            employee.hris_identity.employee_code, build_employee_code(employee.pk)
        )
        self.assertEqual(employee.badge_id, "PEP0042")

    def test_code_can_be_recreated_after_row_removal(self):
        employee = make_employee(
            company=self.company, email="identity-7@test.horilla"
        )
        identity = ensure_employee_identity(employee)
        expected = identity.employee_code
        identity.delete()
        recreated = ensure_employee_identity(employee)
        self.assertEqual(recreated.employee_code, expected)

    def test_concurrent_manual_code_collision_falls_back(self):
        blocker = make_employee(
            company=self.company, email="identity-8@test.horilla"
        )
        employee = make_employee(
            company=self.company, email="identity-9@test.horilla"
        )
        # Occupy the deterministic code with the wrong employee. The row is
        # updated through the queryset so the immutability guard is not the
        # thing under test here.
        EmployeeIdentity.objects.filter(employee=employee).delete()
        EmployeeIdentity.objects.filter(employee=blocker).update(
            employee_code=build_employee_code(employee.pk)
        )
        identity = ensure_employee_identity(employee)
        self.assertNotEqual(identity.employee_code, build_employee_code(employee.pk))
        self.assertTrue(identity.employee_code.startswith("EMP-"))


class EmployeeIdentityAPITests(TestCase):
    def setUp(self):
        set_selected_company(None)
        self.company = make_company("Identity API Co")
        self.owner_user = make_user("identity-owner", password="secret123")
        self.owner = make_employee(
            company=self.company,
            email="identity-owner@test.horilla",
            user=self.owner_user,
        )
        self.other_user = make_user("identity-other", password="secret123")
        make_employee(
            company=self.company,
            email="identity-other@test.horilla",
            user=self.other_user,
        )
        self.hr_user = make_user("identity-hr", password="secret123")
        make_employee(
            company=self.company,
            email="identity-hr@test.horilla",
            user=self.hr_user,
        )
        self.client = APIClient()
        self.client.force_authenticate(self.owner_user)

    def tearDown(self):
        set_selected_company(None)
        super().tearDown()

    def url(self, employee=None):
        employee = employee or self.owner
        return f"/api/v1/employee-management/employees/{employee.pk}/identity/"

    def test_owner_can_read_identity(self):
        response = self.client.get(self.url())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data["employee_code"],
            build_employee_code(self.owner.pk),
        )

    def test_unauthenticated_is_refused(self):
        response = APIClient().get(self.url())
        self.assertIn(response.status_code, (401, 403))

    def test_unrelated_employee_is_refused(self):
        client = APIClient()
        client.force_authenticate(self.other_user)
        response = client.get(self.url())
        self.assertEqual(response.status_code, 403)

    def test_first_party_permission_grants_access(self):
        from django.contrib.auth.models import Permission

        permission = Permission.objects.get(
            content_type__app_label="hris_employee",
            codename="view_employeeidentity",
        )
        self.hr_user.user_permissions.add(permission)
        client = APIClient()
        client.force_authenticate(self.hr_user)
        response = client.get(self.url())
        self.assertEqual(response.status_code, 200)

    def test_missing_employee_is_404(self):
        response = self.client.get(
            "/api/v1/employee-management/employees/999999/identity/"
        )
        self.assertEqual(response.status_code, 404)
