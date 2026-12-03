"""UI boundary tests for JobTitle (Phase 3B Feature 2)."""

from django.contrib.auth.models import Permission
from django.test import TestCase
from django.urls import reverse

from base.models import Department
from horilla.horilla_middlewares import set_selected_company
from horilla.testkit import make_company, make_employee, make_user

from hris_organization.models import Group, JobTitle, Section
from hris_organization.services import save_group, save_job_title, save_section


def org_permissions(*codenames):
    return list(
        Permission.objects.filter(
            content_type__app_label="hris_organization",
            codename__in=codenames,
        )
    )


class JobTitleUITestCase(TestCase):
    def setUp(self):
        set_selected_company(None)
        self.company_a = make_company("JobTitle UI A")
        self.company_b = make_company("JobTitle UI B", hq=False)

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

        self.editor = self._user_with(
            "jobtitle-ui-editor",
            self.company_a,
            "view_jobtitle",
            "add_jobtitle",
            "change_jobtitle",
        )
        self.viewer = self._user_with(
            "jobtitle-ui-viewer", self.company_a, "view_jobtitle"
        )
        self.stranger = self._user_with("jobtitle-ui-stranger", self.company_a)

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

    def test_settings_and_lists_require_permission(self):
        self._login(self.stranger, self.company_a)

        response = self.client.get(reverse("organization-job-title-view"))
        self.assertEqual(response.status_code, 403)

        response = self._hx_get(reverse("organization-job-title-list"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("You Don't Have Permission", response.content.decode())

    def test_lists_and_detail_are_company_scoped(self):
        self._login(self.viewer, self.company_a)

        response = self._hx_get(reverse("organization-job-title-list"))
        self.assertEqual(response.status_code, 200)
        body = response.content.decode()
        self.assertIn(self.title_a.name, body)
        self.assertNotIn(self.title_b.name, body)

        response = self._hx_get(
            reverse("organization-job-title-detail", kwargs={"pk": self.title_b.pk})
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("HX-Redirect", response.headers)

    def test_create_update_and_archive_job_title(self):
        self._login(self.editor, self.company_a)

        response = self._hx_post(
            reverse("organization-job-title-create"),
            {
                "name": "Data Engineer",
                "code": "DATA-ENG",
                "group_id": self.group_a.id,
                "company_id": [self.company_a.id],
                "is_active": "on",
            },
        )
        self.assertEqual(response.status_code, 200)
        job_title = JobTitle.objects.get(name="Data Engineer")
        self.assertEqual(
            set(job_title.company_id.values_list("id", flat=True)),
            {self.company_a.id},
        )

        response = self._hx_post(
            reverse(
                "organization-job-title-update", kwargs={"pk": job_title.pk}
            ),
            {
                "name": "Senior Data Engineer",
                "code": "DATA-ENG",
                "group_id": self.group_a.id,
                "company_id": [self.company_a.id],
                "is_active": "on",
            },
        )
        self.assertEqual(response.status_code, 200)
        job_title.refresh_from_db()
        self.assertEqual(job_title.name, "Senior Data Engineer")

        response = self.client.get(
            reverse(
                "organization-job-title-archive", kwargs={"pk": job_title.pk}
            )
        )
        self.assertEqual(response.status_code, 200)
        job_title.refresh_from_db()
        self.assertFalse(job_title.is_active)

        response = self.client.get(
            reverse(
                "organization-job-title-archive", kwargs={"pk": job_title.pk}
            )
        )
        self.assertEqual(response.status_code, 200)
        job_title.refresh_from_db()
        self.assertTrue(job_title.is_active)

    def test_create_job_title_rejects_out_of_group_company(self):
        self._login(self.editor, self.company_a)

        response = self._hx_post(
            reverse("organization-job-title-create"),
            {
                "name": "Outside",
                "code": "OUT",
                "group_id": self.group_a.id,
                "company_id": [self.company_b.id],
                "is_active": "on",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(JobTitle.objects.filter(name="Outside").exists())

    def test_archive_is_company_scoped(self):
        self._login(self.editor, self.company_a)

        response = self.client.get(
            reverse(
                "organization-job-title-archive", kwargs={"pk": self.title_b.pk}
            )
        )
        self.assertEqual(response.status_code, 404)
        self.title_b.refresh_from_db()
        self.assertTrue(self.title_b.is_active)

    def test_status_filter_includes_archived(self):
        self.title_a.is_active = False
        self.title_a.save(update_fields=["is_active"])
        self._login(self.viewer, self.company_a)

        response = self._hx_get(
            reverse("organization-job-title-list"), {"is_active": "false"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(self.title_a.name, response.content.decode())

        response = self._hx_get(
            reverse("organization-job-title-list"), {"is_active": "true"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(self.title_a.name, response.content.decode())

    def test_viewer_cannot_write_or_archive(self):
        self._login(self.viewer, self.company_a)

        response = self.client.get(
            reverse(
                "organization-job-title-archive", kwargs={"pk": self.title_a.pk}
            )
        )
        self.assertEqual(response.status_code, 403)
        self.title_a.refresh_from_db()
        self.assertTrue(self.title_a.is_active)

        response = self._hx_post(
            reverse("organization-job-title-create"),
            {
                "name": "Unauthorized",
                "code": "NOPE",
                "group_id": self.group_a.id,
                "company_id": [self.company_a.id],
                "is_active": "on",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("You Don't Have Permission", response.content.decode())
        self.assertFalse(JobTitle.objects.filter(name="Unauthorized").exists())

    def test_invalid_effective_dates_are_reported(self):
        self._login(self.editor, self.company_a)

        response = self._hx_post(
            reverse("organization-job-title-create"),
            {
                "name": "Backwards",
                "code": "BACK",
                "group_id": self.group_a.id,
                "company_id": [self.company_a.id],
                "effective_from": "2026-06-01",
                "effective_to": "2026-05-01",
                "is_active": "on",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("must be on or after", response.content.decode())
        self.assertFalse(JobTitle.objects.filter(name="Backwards").exists())
