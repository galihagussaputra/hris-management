"""UI boundary tests for PositionTitleMapping (Phase 3B Feature 4)."""

from django.contrib.auth.models import Permission
from django.test import TestCase
from django.urls import reverse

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


def org_permissions(*codenames):
    return list(
        Permission.objects.filter(
            content_type__app_label="hris_organization",
            codename__in=codenames,
        )
    )


class PositionTitleMappingUITestCase(TestCase):
    def setUp(self):
        set_selected_company(None)
        self.company_a = make_company("Mapping UI A")
        self.company_b = make_company("Mapping UI B", hq=False)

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

        self.editor = self._user_with(
            "mapping-ui-editor",
            self.company_a,
            "view_positiontitlemapping",
            "add_positiontitlemapping",
            "change_positiontitlemapping",
            "delete_positiontitlemapping",
        )
        self.viewer = self._user_with(
            "mapping-ui-viewer",
            self.company_a,
            "view_positiontitlemapping",
        )
        self.stranger = self._user_with("mapping-ui-stranger", self.company_a)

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
        name = f"organization-position-title-mapping-{action}"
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
        self.assertIn(self.position_a.job_position, body)
        self.assertNotIn(self.position_b.job_position, body)

        response = self._hx_get(self._url("detail", self.mapping_b.pk))
        self.assertEqual(response.status_code, 200)
        self.assertIn("HX-Redirect", response.headers)

    def test_create_and_update_mapping(self):
        self._login(self.editor, self.company_a)

        response = self._hx_post(
            self._url("create"),
            {
                "job_position": self.position_a2.id,
                "job_title": self.title_a2.id,
            },
        )
        self.assertEqual(response.status_code, 200)
        mapping = PositionTitleMapping.objects.get(job_position=self.position_a2)
        self.assertEqual(mapping.job_title, self.title_a2)
        self.assertEqual(mapping.mapped_by, self.editor)

        response = self._hx_post(
            self._url("update", mapping.pk),
            {
                "job_position": self.position_a2.id,
                "job_title": self.title_a.id,
            },
        )
        self.assertEqual(response.status_code, 200)
        mapping.refresh_from_db()
        self.assertEqual(mapping.job_title, self.title_a)

    def test_duplicate_mapping_for_position_is_reported(self):
        self._login(self.editor, self.company_a)

        response = self._hx_post(
            self._url("create"),
            {
                "job_position": self.position_a.id,
                "job_title": self.title_a2.id,
            },
        )
        self.assertEqual(response.status_code, 200)
        # Duplicate is reported as a form field error; assert the field error
        # (locale-independent) and that no duplicate mapping was created.
        form = response.context["form"]
        self.assertIn("job_position", form.errors)
        self.assertTrue(form.errors["job_position"])
        self.assertEqual(
            PositionTitleMapping.objects.filter(
                job_position=self.position_a
            ).count(),
            1,
        )

    def test_create_rejects_out_of_scope_title(self):
        self._login(self.editor, self.company_a)

        response = self._hx_post(
            self._url("create"),
            {
                "job_position": self.position_a2.id,
                "job_title": self.title_b.id,
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(
            PositionTitleMapping.objects.filter(
                job_position=self.position_a2
            ).exists()
        )

    def test_delete_removes_only_the_mapping(self):
        self._login(self.editor, self.company_a)

        response = self.client.get(self._url("delete", self.mapping_a.pk))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(
            PositionTitleMapping.objects.filter(pk=self.mapping_a.pk).exists()
        )
        self.assertTrue(JobPosition.objects.filter(pk=self.position_a.pk).exists())
        self.assertTrue(JobTitle.objects.filter(pk=self.title_a.pk).exists())

    def test_delete_is_company_scoped(self):
        self._login(self.editor, self.company_a)

        response = self.client.get(self._url("delete", self.mapping_b.pk))
        self.assertEqual(response.status_code, 404)
        self.assertTrue(
            PositionTitleMapping.objects.filter(pk=self.mapping_b.pk).exists()
        )

    def test_viewer_cannot_write_or_delete(self):
        self._login(self.viewer, self.company_a)

        response = self.client.get(self._url("delete", self.mapping_a.pk))
        self.assertEqual(response.status_code, 403)
        self.assertTrue(
            PositionTitleMapping.objects.filter(pk=self.mapping_a.pk).exists()
        )

        response = self._hx_post(
            self._url("create"),
            {
                "job_position": self.position_a2.id,
                "job_title": self.title_a2.id,
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("You Don't Have Permission", response.content.decode())
        self.assertFalse(
            PositionTitleMapping.objects.filter(
                job_position=self.position_a2
            ).exists()
        )

    def test_search_and_department_filter(self):
        self._login(self.viewer, self.company_a)

        response = self._hx_get(self._url("list"), {"search": "Seat A"})
        self.assertEqual(response.status_code, 200)
        body = response.content.decode()
        self.assertIn(self.position_a.job_position, body)
        self.assertNotIn(self.position_b.job_position, body)

        response = self._hx_get(
            self._url("list"), {"department_id": self.department.id}
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(self.position_a.job_position, response.content.decode())
