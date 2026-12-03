"""UI boundary tests for Section and Group (Phase 3B Feature 1)."""

from django.contrib.auth.models import Permission
from django.test import TestCase
from django.urls import reverse

from base.models import Department
from horilla.horilla_middlewares import set_selected_company
from horilla.testkit import make_company, make_employee, make_user

from hris_organization.models import Group, Section
from hris_organization.services import save_group, save_section


def org_permissions(*codenames):
    return list(
        Permission.objects.filter(
            content_type__app_label="hris_organization",
            codename__in=codenames,
        )
    )


class OrganizationUITestCase(TestCase):
    def setUp(self):
        set_selected_company(None)
        self.company_a = make_company("Org UI A")
        self.company_b = make_company("Org UI B", hq=False)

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

        self.editor = self._user_with("org-ui-editor", self.company_a, "view_section", "add_section", "change_section", "view_group", "add_group", "change_group")
        self.viewer = self._user_with("org-ui-viewer", self.company_a, "view_section", "view_group")
        self.stranger = self._user_with("org-ui-stranger", self.company_a)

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
        """Horilla CBV screens are only served to HTMX requests."""
        return self.client.get(url, data or {}, HTTP_HX_REQUEST="true")

    def _hx_post(self, url, data):
        return self.client.post(url, data, HTTP_HX_REQUEST="true")

    def test_settings_and_lists_require_permission(self):
        self._login(self.stranger, self.company_a)

        response = self.client.get(reverse("organization-section-view"))
        self.assertEqual(response.status_code, 403)

        response = self.client.get(reverse("organization-group-view"))
        self.assertEqual(response.status_code, 403)

        response = self._hx_get(reverse("organization-section-list"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("You Don't Have Permission", response.content.decode())

    def test_lists_and_detail_are_company_scoped(self):
        self._login(self.viewer, self.company_a)

        response = self._hx_get(reverse("organization-section-list"))
        self.assertEqual(response.status_code, 200)
        body = response.content.decode()
        self.assertIn(self.section_a.name, body)
        self.assertNotIn(self.section_b.name, body)

        response = self._hx_get(reverse("organization-group-list"))
        self.assertEqual(response.status_code, 200)
        body = response.content.decode()
        self.assertIn(self.group_a.name, body)
        self.assertNotIn(self.group_b.name, body)

        response = self._hx_get(
            reverse("organization-section-detail", kwargs={"pk": self.section_b.pk})
        )
        # The generic detail view returns an HTMX redirect to the previous
        # page when the object is outside the caller's company scope.
        self.assertEqual(response.status_code, 200)
        self.assertIn("HX-Redirect", response.headers)

    def test_create_update_and_archive_section(self):
        self._login(self.editor, self.company_a)

        response = self._hx_post(
            reverse("organization-section-create"),
            {
                "name": "Data",
                "code": "DATA",
                "department_id": self.department.id,
                "company_id": [self.company_a.id],
                "is_active": "on",
            },
        )
        self.assertEqual(response.status_code, 200)
        section = Section.objects.get(name="Data")
        self.assertEqual(
            set(section.company_id.values_list("id", flat=True)),
            {self.company_a.id},
        )

        response = self._hx_post(
            reverse("organization-section-update", kwargs={"pk": section.pk}),
            {
                "name": "Data Platform",
                "code": "DATA",
                "department_id": self.department.id,
                "company_id": [self.company_a.id],
                "is_active": "on",
            },
        )
        self.assertEqual(response.status_code, 200)
        section.refresh_from_db()
        self.assertEqual(section.name, "Data Platform")

        response = self.client.get(
            reverse("organization-section-archive", kwargs={"pk": section.pk})
        )
        self.assertEqual(response.status_code, 200)
        section.refresh_from_db()
        self.assertFalse(section.is_active)

        response = self.client.get(
            reverse("organization-section-archive", kwargs={"pk": section.pk})
        )
        self.assertEqual(response.status_code, 200)
        section.refresh_from_db()
        self.assertTrue(section.is_active)

    def test_create_group_rejects_out_of_scope_company(self):
        self._login(self.editor, self.company_a)

        response = self._hx_post(
            reverse("organization-group-create"),
            {
                "name": "Outside",
                "code": "OUT",
                "section_id": self.section_a.id,
                "company_id": [self.company_b.id],
                "is_active": "on",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Group.objects.filter(name="Outside").exists())

    def test_archive_is_company_scoped(self):
        self._login(self.editor, self.company_a)

        response = self.client.get(
            reverse("organization-group-archive", kwargs={"pk": self.group_b.pk})
        )
        self.assertEqual(response.status_code, 404)
        self.group_b.refresh_from_db()
        self.assertTrue(self.group_b.is_active)

    def test_status_filter_includes_archived(self):
        self.group_a.is_active = False
        self.group_a.save(update_fields=["is_active"])
        self._login(self.viewer, self.company_a)

        response = self._hx_get(
            reverse("organization-group-list"), {"is_active": "false"}
        )
        self.assertEqual(response.status_code, 200)
        body = response.content.decode()
        self.assertIn(self.group_a.name, body)

        response = self._hx_get(
            reverse("organization-group-list"), {"is_active": "true"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(self.group_a.name, response.content.decode())

    def test_viewer_cannot_write_or_archive(self):
        self._login(self.viewer, self.company_a)

        response = self.client.get(
            reverse("organization-section-archive", kwargs={"pk": self.section_a.pk})
        )
        self.assertEqual(response.status_code, 403)
        self.section_a.refresh_from_db()
        self.assertTrue(self.section_a.is_active)

        response = self._hx_post(
            reverse("organization-section-create"),
            {
                "name": "Unauthorized",
                "code": "NOPE",
                "department_id": self.department.id,
                "company_id": [self.company_a.id],
                "is_active": "on",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("You Don't Have Permission", response.content.decode())
        self.assertFalse(Section.objects.filter(name="Unauthorized").exists())

    def test_invalid_effective_dates_are_reported(self):
        self._login(self.editor, self.company_a)

        response = self._hx_post(
            reverse("organization-section-create"),
            {
                "name": "Backwards",
                "code": "BACK",
                "department_id": self.department.id,
                "company_id": [self.company_a.id],
                "effective_from": "2026-06-01",
                "effective_to": "2026-05-01",
                "is_active": "on",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("must be on or after", response.content.decode())
        self.assertFalse(Section.objects.filter(name="Backwards").exists())
