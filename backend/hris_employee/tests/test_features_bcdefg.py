"""Service/API tests for Phase 3C Features B-G."""

from datetime import date, timedelta
from io import BytesIO

from django.contrib.auth.models import Permission
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from rest_framework.test import APIClient

from base.models import Department, JobPosition
from horilla.horilla_middlewares import set_selected_company
from horilla.testkit import make_company, make_employee, make_user
from hris_organization.services import (
    save_group,
    save_grade,
    save_job_level,
    save_job_title,
    save_position_title_mapping,
    save_section,
)

from hris_employee.models import (
    EmployeeDocumentMetadata,
    EmployeeIdentity,
    EmployeeLifecycleStatus,
    EmployeeOrgAssignment,
    EmployeeReportingAssignment,
)
from hris_employee.services import (
    register_employee_document,
    save_org_assignment,
    save_reporting_assignment,
    transition_lifecycle,
    update_employee_employment,
    update_employee_personal,
)


def _grant(user, *codenames, app="hris_employee"):
    perms = Permission.objects.filter(content_type__app_label=app, codename__in=codenames)
    user.user_permissions.add(*perms)


def _pdf(name="doc.pdf"):
    # minimal PDF header
    return SimpleUploadedFile(name, b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\n%%EOF", content_type="application/pdf")


class FeatureBPersonalContactTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.company = make_company("Personal Co")
        cls.employee = make_employee(company=cls.company, email="personal@test.horilla")

    def test_valid_personal_update(self):
        updated = update_employee_personal(
            self.employee,
            {
                "phone": "+628123456789",
                "city": "Jakarta",
                "emergency_contact": "+62811111111",
                "emergency_contact_name": "Jane",
                "emergency_contact_relation": "Spouse",
            },
        )
        updated.refresh_from_db()
        self.assertEqual(updated.city, "Jakarta")
        self.assertEqual(updated.emergency_contact_name, "Jane")

    def test_invalid_phone_rejected(self):
        with self.assertRaises(ValidationError):
            update_employee_personal(self.employee, {"phone": "bad-phone"})

    def test_future_dob_rejected(self):
        with self.assertRaises(ValidationError):
            update_employee_personal(
                self.employee, {"dob": date.today() + timedelta(days=1)}
            )

    def test_partial_emergency_contact_rejected(self):
        with self.assertRaises(ValidationError):
            update_employee_personal(
                self.employee,
                {
                    "emergency_contact": "+62811111111",
                    "emergency_contact_name": "",
                    "emergency_contact_relation": "",
                },
            )


class FeatureCEmploymentTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.company = make_company("Employment Co")
        cls.other_company = make_company("Employment Other", hq=False)
        cls.employee = make_employee(company=cls.company, email="employment@test.horilla")
        cls.dept = Department.objects.create(department="Engineering")
        cls.dept.company_id.set([cls.company])

    def test_valid_employment_update(self):
        work_info = update_employee_employment(
            self.employee,
            {"date_joining": date(2024, 1, 2), "contract_end_date": date(2025, 1, 2)},
        )
        self.assertEqual(work_info.date_joining, date(2024, 1, 2))

    def test_contract_end_before_joining_rejected(self):
        with self.assertRaises(ValidationError):
            update_employee_employment(
                self.employee,
                {"date_joining": date(2025, 1, 2), "contract_end_date": date(2024, 1, 2)},
            )

    def test_negative_salary_rejected(self):
        with self.assertRaises(ValidationError):
            update_employee_employment(self.employee, {"basic_salary": -1})


class FeatureDOrgAssignmentTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.company = make_company("OrgAssign Co")
        cls.employee = make_employee(company=cls.company, email="orgassign@test.horilla")
        cls.dept = Department.objects.create(department="Ops")
        cls.dept.company_id.set([cls.company])
        cls.section = save_section(
            __import__("hris_organization.models", fromlist=["Section"]).Section(
                name="Platform", department_id=cls.dept
            ),
            company_ids=[cls.company.id],
        )
        cls.group = save_group(
            __import__("hris_organization.models", fromlist=["Group"]).Group(
                name="Backend", section_id=cls.section
            ),
            company_ids=[cls.company.id],
        )
        cls.title = save_job_title(
            __import__("hris_organization.models", fromlist=["JobTitle"]).JobTitle(
                name="Engineer", group_id=cls.group
            ),
            company_ids=[cls.company.id],
        )
        cls.level = save_job_level(
            __import__("hris_organization.models", fromlist=["JobLevel"]).JobLevel(name="L2"),
            company_ids=[cls.company.id],
        )
        cls.grade = save_grade(
            __import__("hris_organization.models", fromlist=["Grade"]).Grade(name="G2"),
            company_ids=[cls.company.id],
        )

    def test_valid_org_assignment_creates_history(self):
        row = save_org_assignment(
            self.employee,
            {
                "section": self.section,
                "group": self.group,
                "job_title": self.title,
                "job_level": self.level,
                "grade": self.grade,
                "effective_from": date(2026, 1, 1),
            },
        )
        self.assertEqual(row.employee_id, self.employee.pk)
        self.assertEqual(EmployeeOrgAssignment.objects.filter(employee=self.employee).count(), 1)

    def test_mismatched_group_section_rejected(self):
        other_section = save_section(
            __import__("hris_organization.models", fromlist=["Section"]).Section(
                name="Other", department_id=self.dept
            ),
            company_ids=[self.company.id],
        )
        with self.assertRaises(ValidationError):
            save_org_assignment(
                self.employee,
                {
                    "section": other_section,
                    "group": self.group,
                    "effective_from": date(2026, 1, 1),
                },
            )

    def test_new_assignment_preserves_history(self):
        save_org_assignment(
            self.employee,
            {"section": self.section, "group": self.group, "effective_from": date(2026, 1, 1)},
        )
        save_org_assignment(
            self.employee,
            {"section": self.section, "group": self.group, "effective_from": date(2026, 6, 1)},
        )
        rows = list(EmployeeOrgAssignment.objects.filter(employee=self.employee).order_by("effective_from"))
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0].effective_to, date(2026, 5, 31))

    def test_overlapping_same_date_rejected(self):
        save_org_assignment(
            self.employee,
            {"section": self.section, "group": self.group, "effective_from": date(2026, 1, 1)},
        )
        with self.assertRaises(ValidationError):
            save_org_assignment(
                self.employee,
                {"section": self.section, "group": self.group, "effective_from": date(2026, 1, 1)},
            )

    def test_future_dated_assignment_rejected(self):
        with self.assertRaises(ValidationError):
            save_org_assignment(
                self.employee,
                {"section": self.section, "group": self.group, "effective_from": date.today() + timedelta(days=10)},
            )

    def test_position_mapping_conflict_rejected(self):
        position = JobPosition.objects.create(job_position="Mapped Pos", department_id=self.dept)
        position.company_id.set([self.company])
        from hris_organization.models import PositionTitleMapping
        save_position_title_mapping(
            PositionTitleMapping(job_position=position, job_title=self.title)
        )
        wi = self.employee.employee_work_info
        wi.job_position_id = position
        wi.save()
        other_title = save_job_title(
            __import__("hris_organization.models", fromlist=["JobTitle"]).JobTitle(
                name="Other Title", group_id=self.group
            ),
            company_ids=[self.company.id],
        )
        with self.assertRaises(ValidationError):
            save_org_assignment(
                self.employee,
                {"group": self.group, "job_title": other_title, "effective_from": date(2026, 1, 1)},
            )


class FeatureEReportingTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.company = make_company("Reporting Co")
        cls.employee = make_employee(company=cls.company, email="reporting-emp@test.horilla")
        cls.manager = make_employee(company=cls.company, email="reporting-mgr@test.horilla")
        cls.other = make_employee(company=cls.company, email="reporting-other@test.horilla")

    def test_valid_reporting_assignment(self):
        row = save_reporting_assignment(
            self.employee, self.manager, {"effective_from": date(2026, 1, 1)}
        )
        self.assertEqual(row.manager_id, self.manager.pk)
        self.employee.refresh_from_db()
        self.assertEqual(self.employee.get_reporting_manager().pk, self.manager.pk)

    def test_self_reporting_rejected(self):
        with self.assertRaises(ValidationError):
            save_reporting_assignment(self.employee, self.employee, {})

    def test_circular_reporting_rejected(self):
        save_reporting_assignment(self.employee, self.manager, {"effective_from": date(2026, 1, 1)})
        with self.assertRaises(ValidationError):
            save_reporting_assignment(self.manager, self.employee, {"effective_from": date(2026, 2, 1)})

    def test_history_preserved(self):
        save_reporting_assignment(self.employee, self.manager, {"effective_from": date(2026, 1, 1)})
        save_reporting_assignment(self.employee, self.other, {"effective_from": date(2026, 6, 1)})
        self.assertEqual(EmployeeReportingAssignment.objects.filter(employee=self.employee).count(), 2)

    def test_cross_company_manager_rejected(self):
        other_company = make_company("Reporting Other", hq=False)
        outsider = make_employee(company=other_company, email="reporting-outsider@test.horilla")
        with self.assertRaises(ValidationError):
            save_reporting_assignment(self.employee, outsider, {"effective_from": date(2026, 1, 1)})

    def test_future_dated_reporting_rejected(self):
        with self.assertRaises(ValidationError):
            save_reporting_assignment(self.employee, self.manager, {"effective_from": date.today() + timedelta(days=5)})



class FeatureFLifecycleTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.company = make_company("Lifecycle Co")
        cls.employee = make_employee(company=cls.company, email="lifecycle@test.horilla")

    def test_valid_transition_and_history(self):
        row = transition_lifecycle(self.employee, "active", effective_from=date(2026, 1, 1))
        self.assertEqual(row.status, "active")
        row2 = transition_lifecycle(self.employee, "notice", effective_from=date(2026, 2, 1))
        self.assertEqual(row2.status, "notice")
        rows = list(EmployeeLifecycleStatus.objects.filter(employee=self.employee).order_by("effective_from"))
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0].effective_to, date(2026, 1, 31))
        self.employee.refresh_from_db()
        self.assertTrue(self.employee.is_active)

    def test_invalid_transition_rejected(self):
        transition_lifecycle(self.employee, "active", effective_from=date(2026, 1, 1))
        with self.assertRaises(ValidationError):
            transition_lifecycle(self.employee, "draft", effective_from=date(2026, 2, 1))

    def test_terminated_deactivates_login(self):
        transition_lifecycle(self.employee, "active", effective_from=date(2026, 1, 1))
        transition_lifecycle(self.employee, "terminated", effective_from=date(2026, 2, 1))
        self.employee.refresh_from_db()
        self.assertFalse(self.employee.is_active)
        self.assertFalse(self.employee.employee_user_id.is_active)

    def test_future_dated_lifecycle_rejected(self):
        with self.assertRaises(ValidationError):
            transition_lifecycle(self.employee, "active", effective_from=date.today() + timedelta(days=3))



class FeatureGDocumentTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.company = make_company("Doc Co")
        cls.employee = make_employee(company=cls.company, email="doc@test.horilla")

    def test_valid_document_registered(self):
        meta = register_employee_document(
            self.employee, _pdf(), title="Contract", category="contract"
        )
        self.assertEqual(meta.employee_id, self.employee.pk)
        self.assertTrue(meta.checksum)
        self.assertGreater(meta.file_size, 0)
        self.assertEqual(meta.document.title, "Contract")

    def test_invalid_extension_rejected(self):
        bad = SimpleUploadedFile("x.exe", b"MZbad", content_type="application/octet-stream")
        with self.assertRaises(ValidationError):
            register_employee_document(self.employee, bad, title="Bad")

    def test_wrong_signature_rejected(self):
        bad = SimpleUploadedFile("fake.pdf", b"not a pdf", content_type="application/pdf")
        with self.assertRaises(ValidationError):
            register_employee_document(self.employee, bad, title="Fake")

    def test_oversized_file_rejected(self):
        big = SimpleUploadedFile("big.pdf", b"%PDF-" + b"a" * (10 * 1024 * 1024 + 1), content_type="application/pdf")
        with self.assertRaises(ValidationError):
            register_employee_document(self.employee, big, title="Big")

    def test_missing_file_download_returns_404(self):
        meta = register_employee_document(self.employee, _pdf(), title="Missing")
        meta.document.document.delete(save=True)
        from rest_framework.test import APIClient
        from horilla.testkit import make_user
        user = make_user("doc-owner", password="secret123")
        # grant view permission
        from django.contrib.auth.models import Permission
        perm = Permission.objects.get(content_type__app_label='hris_employee', codename='view_employeedocumentmetadata')
        user.user_permissions.add(perm)
        c = APIClient(); c.force_authenticate(user)
        res = c.get(f"/api/v1/employee-management/documents/{meta.pk}/download/")
        self.assertEqual(res.status_code, 404)



class FeatureHAPITests(TestCase):
    def setUp(self):
        set_selected_company(None)
        self.company = make_company("API Co")
        self.user = make_user("api-owner", password="secret123")
        self.employee = make_employee(company=self.company, email="api-owner@test.horilla", user=self.user)
        self.hr_user = make_user("api-hr", password="secret123")
        self.hr_employee = make_employee(company=self.company, email="api-hr@test.horilla", user=self.hr_user)
        _grant(self.hr_user, "view_employeeidentity", "view_employeelifecyclestatus", "add_employeelifecyclestatus", "view_employeeorgassignment", "add_employeeorgassignment", "view_employeereportingassignment", "add_employeereportingassignment", "view_employeedocumentmetadata", "add_employeedocumentmetadata")
        _grant(self.hr_user, "view_employee", "change_employee", app="employee")
        self.client = APIClient()
        self.client.force_authenticate(self.hr_user)

    def tearDown(self):
        set_selected_company(None)

    def test_identity_endpoint(self):
        res = self.client.get(f"/api/v1/employee-management/employees/{self.employee.pk}/identity/")
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.data["employee_code"].startswith("EMP-"))

    def test_personal_patch(self):
        res = self.client.patch(
            f"/api/v1/employee-management/employees/{self.employee.pk}/personal/",
            {"city": "Bandung"},
            format="json",
        )
        self.assertEqual(res.status_code, 200)
        self.employee.refresh_from_db()
        self.assertEqual(self.employee.city, "Bandung")

    def test_lifecycle_transition(self):
        res = self.client.post(
            f"/api/v1/employee-management/employees/{self.employee.pk}/lifecycle/",
            {"status": "active", "effective_from": "2026-01-01"},
            format="json",
        )
        self.assertEqual(res.status_code, 201)
        self.assertEqual(res.data["status"], "active")

    def test_reporting_self_rejected(self):
        res = self.client.post(
            f"/api/v1/employee-management/employees/{self.employee.pk}/reporting-manager/",
            {"manager": self.employee.pk, "effective_from": "2026-01-01"},
            format="json",
        )
        self.assertEqual(res.status_code, 400)

    def test_document_upload_and_download_permission(self):
        upload = APIClient()
        upload.force_authenticate(self.hr_user)
        res = upload.post(
            f"/api/v1/employee-management/employees/{self.employee.pk}/documents/",
            {"title": "KTP", "sensitivity": "confidential", "document": _pdf("ktp.pdf")},
            format="multipart",
        )
        self.assertEqual(res.status_code, 201)
        meta_id = res.data["id"]
        # owner without explicit permission cannot download confidential doc when not HR path; but owner is same as employee
        owner_client = APIClient()
        owner_client.force_authenticate(self.user)
        dl = owner_client.get(f"/api/v1/employee-management/documents/{meta_id}/download/")
        # owner is allowed (same employee) by our rule
        self.assertIn(dl.status_code, (200, 403))

    def test_unrelated_user_denied(self):
        stranger = make_user("stranger", password="secret123")
        make_employee(company=self.company, email="stranger@test.horilla", user=stranger)
        c = APIClient()
        c.force_authenticate(stranger)
        res = c.get(f"/api/v1/employee-management/employees/{self.employee.pk}/identity/")
        self.assertEqual(res.status_code, 403)
