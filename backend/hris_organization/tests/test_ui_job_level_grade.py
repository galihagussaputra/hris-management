"""UI boundary tests for JobLevel and Grade (Phase 3B Feature 3)."""

from django.contrib.auth.models import Permission
from django.test import TestCase
from django.urls import reverse

from horilla.horilla_middlewares import set_selected_company
from horilla.testkit import make_company, make_employee, make_user

from hris_organization.models import Grade, JobLevel
from hris_organization.services import save_grade, save_job_level


def org_permissions(*codenames):
    return list(
        Permission.objects.filter(
            content_type__app_label="hris_organization",
            codename__in=codenames,
        )
    )


class TaxonomyUITestCaseMixin:
    model = None
    save_service = None
    permission_model = None
    route_prefix = None

    def setUp(self):
        set_selected_company(None)
        self.company_a = make_company(f"{self.permission_model} UI A")
        self.company_b = make_company(f"{self.permission_model} UI B", hq=False)

        self.record_a = self.save_service(
            self.model(name="Senior", code="L3"),
            company_ids=[self.company_a.id],
        )
        self.record_b = self.save_service(
            self.model(name="Senior B", code="L3B"),
            company_ids=[self.company_b.id],
        )

        self.editor = self._user_with(
            f"{self.permission_model}-ui-editor",
            self.company_a,
            f"view_{self.permission_model}",
            f"add_{self.permission_model}",
            f"change_{self.permission_model}",
        )
        self.viewer = self._user_with(
            f"{self.permission_model}-ui-viewer",
            self.company_a,
            f"view_{self.permission_model}",
        )
        self.stranger = self._user_with(
            f"{self.permission_model}-ui-stranger", self.company_a
        )

    def tearDown(self):
        set_selected_company(None)
        super().tearDown()

    def _user_with(self, username, company, *codenames):
        user = make_user(username, password="secret123")
        if codenames:
            user.user_permissions.add(*org_permissions(*codenames))
        make_employee(
            company=company,
            email=f"{username}@test.horilla",
            user=user,
        )
        return user

    def _login(self, user, company):
        self.client.force_login(user)
        session = self.client.session
        session["selected_company"] = str(company.id)
        session.save()

    def _hx_get(self, url, data=None):
        return self.client.get(url, data or {}, HTTP_HX_REQUEST="true")

    def _hx_post(self, url, data):
        return self.client.post(url, data, HTTP_HX_REQUEST="true")

    def _url(self, action, pk=None):
        name = f"organization-{self.route_prefix}-{action}"
        if pk is None:
            return reverse(name)
        return reverse(name, kwargs={"pk": pk})

    def test_settings_and_lists_require_permission(self):
        self._login(self.stranger, self.company_a)

        response = self.client.get(self._url("view"))
        self.assertEqual(response.status_code, 403)

        response = self._hx_get(self._url("list"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("You Don't Have Permission", response.content.decode())

    def test_lists_and_detail_are_company_scoped(self):
        self._login(self.viewer, self.company_a)

        response = self._hx_get(self._url("list"))
        self.assertEqual(response.status_code, 200)
        body = response.content.decode()
        self.assertIn(self.record_a.name, body)
        self.assertNotIn(self.record_b.name, body)

        response = self._hx_get(self._url("detail", self.record_b.pk))
        self.assertEqual(response.status_code, 200)
        self.assertIn("HX-Redirect", response.headers)

    def test_create_update_and_archive(self):
        self._login(self.editor, self.company_a)

        response = self._hx_post(
            self._url("create"),
            {
                "name": "Lead",
                "code": "L4",
                "company_id": [self.company_a.id],
                "is_active": "on",
            },
        )
        self.assertEqual(response.status_code, 200)
        record = self.model.objects.get(name="Lead")
        self.assertEqual(
            set(record.company_id.values_list("id", flat=True)),
            {self.company_a.id},
        )

        response = self._hx_post(
            self._url("update", record.pk),
            {
                "name": "Staff",
                "code": "L4",
                "company_id": [self.company_a.id],
                "is_active": "on",
            },
        )
        self.assertEqual(response.status_code, 200)
        record.refresh_from_db()
        self.assertEqual(record.name, "Staff")

        response = self.client.get(self._url("archive", record.pk))
        self.assertEqual(response.status_code, 200)
        record.refresh_from_db()
        self.assertFalse(record.is_active)

        response = self.client.get(self._url("archive", record.pk))
        self.assertEqual(response.status_code, 200)
        record.refresh_from_db()
        self.assertTrue(record.is_active)

    def test_create_rejects_out_of_scope_company(self):
        self._login(self.editor, self.company_a)

        response = self._hx_post(
            self._url("create"),
            {
                "name": "Outside",
                "code": "OUT",
                "company_id": [self.company_b.id],
                "is_active": "on",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(self.model.objects.filter(name="Outside").exists())

    def test_duplicate_name_within_company_is_reported(self):
        self._login(self.editor, self.company_a)

        response = self._hx_post(
            self._url("create"),
            {
                "name": "Senior",
                "code": "L3X",
                "company_id": [self.company_a.id],
                "is_active": "on",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("must be unique", response.content.decode())
        self.assertEqual(
            self.model.objects.filter(
                name="Senior", company_id=self.company_a
            ).count(),
            1,
        )

    def test_archive_is_company_scoped(self):
        self._login(self.editor, self.company_a)

        response = self.client.get(self._url("archive", self.record_b.pk))
        self.assertEqual(response.status_code, 404)
        self.record_b.refresh_from_db()
        self.assertTrue(self.record_b.is_active)

    def test_status_filter_includes_archived(self):
        self.record_a.is_active = False
        self.record_a.save(update_fields=["is_active"])
        self._login(self.viewer, self.company_a)

        response = self._hx_get(self._url("list"), {"is_active": "false"})
        self.assertEqual(response.status_code, 200)
        self.assertIn(self.record_a.name, response.content.decode())

        response = self._hx_get(self._url("list"), {"is_active": "true"})
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(self.record_a.name, response.content.decode())

    def test_viewer_cannot_write_or_archive(self):
        self._login(self.viewer, self.company_a)

        response = self.client.get(self._url("archive", self.record_a.pk))
        self.assertEqual(response.status_code, 403)
        self.record_a.refresh_from_db()
        self.assertTrue(self.record_a.is_active)

        response = self._hx_post(
            self._url("create"),
            {
                "name": "Unauthorized",
                "code": "NOPE",
                "company_id": [self.company_a.id],
                "is_active": "on",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("You Don't Have Permission", response.content.decode())
        self.assertFalse(self.model.objects.filter(name="Unauthorized").exists())

    def test_invalid_effective_dates_are_reported(self):
        self._login(self.editor, self.company_a)

        response = self._hx_post(
            self._url("create"),
            {
                "name": "Backwards",
                "code": "BACK",
                "company_id": [self.company_a.id],
                "effective_from": "2026-06-01",
                "effective_to": "2026-05-01",
                "is_active": "on",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("must be on or after", response.content.decode())
        self.assertFalse(self.model.objects.filter(name="Backwards").exists())


class JobLevelUITestCase(TaxonomyUITestCaseMixin, TestCase):
    model = JobLevel
    save_service = staticmethod(save_job_level)
    permission_model = "joblevel"
    route_prefix = "job-level"


class GradeUITestCase(TaxonomyUITestCaseMixin, TestCase):
    model = Grade
    save_service = staticmethod(save_grade)
    permission_model = "grade"
    route_prefix = "grade"
