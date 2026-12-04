"""Navigation and permission integration for the Phase 3B organization screens."""

from __future__ import annotations

from django.contrib.auth.models import Permission
from django.test import RequestFactory, TestCase
from django.urls import reverse

from horilla.horilla_middlewares import set_selected_company
from horilla.menu import get_settings_menu
from horilla.testkit import make_company, make_employee, make_user

# Settings-menu label, permission codename and page URL for each first-party
# organization feature. The label is what the settings sidebar renders.
ORG_MENU_ENTRIES = (
    ("Sections", "view_section", "organization-section-view"),
    ("Groups", "view_group", "organization-group-view"),
    ("Job Titles", "view_jobtitle", "organization-job-title-view"),
    ("Job Levels", "view_joblevel", "organization-job-level-view"),
    ("Grades", "view_grade", "organization-grade-view"),
    (
        "Position Title Mappings",
        "view_positiontitlemapping",
        "organization-position-title-mapping-view",
    ),
)


def org_permission(codename: str) -> Permission:
    return Permission.objects.get(
        content_type__app_label="hris_organization", codename=codename
    )


def menu_labels(request) -> set[str]:
    labels: set[str] = set()
    for section in get_settings_menu(request):
        for item in section["items"]:
            labels.add(str(item["label"]))
    return labels


class OrganizationSettingsNavigationTests(TestCase):
    def setUp(self):
        set_selected_company(None)
        self.company = make_company("Org Nav Ltd")
        self.user = make_user("org-nav-user", password="secret123")
        make_employee(
            company=self.company,
            email="org-nav-user@test.horilla",
            user=self.user,
        )

    def tearDown(self):
        set_selected_company(None)
        super().tearDown()

    def _request(self, user):
        request = RequestFactory().get("/settings/")
        request.user = user
        request.session = {}
        return request

    def _grant(self, *codenames):
        self.user.user_permissions.add(
            *(org_permission(codename) for codename in codenames)
        )
        # Permission resolution is cached on the user instance, so replace it
        # with a fresh read after the grant.
        self.user = type(self.user).objects.get(pk=self.user.pk)

    def test_no_org_permission_hides_every_org_menu_entry(self):
        labels = menu_labels(self._request(self.user))
        for label, _codename, _url_name in ORG_MENU_ENTRIES:
            self.assertNotIn(label, labels)

    def test_each_view_permission_reveals_only_its_own_entry(self):
        for label, codename, _url_name in ORG_MENU_ENTRIES:
            with self.subTest(codename=codename):
                self.user.user_permissions.clear()
                self._grant(codename)
                labels = menu_labels(self._request(self.user))
                self.assertIn(label, labels)
                for other_label, _other_codename, _other_url in ORG_MENU_ENTRIES:
                    if other_label == label:
                        continue
                    self.assertNotIn(other_label, labels)

    def test_menu_entry_links_to_the_registered_page(self):
        self._grant(*(codename for _label, codename, _url in ORG_MENU_ENTRIES))
        request = self._request(self.user)
        expected_urls = {
            str(reverse(url_name))
            for _label, _codename, url_name in ORG_MENU_ENTRIES
        }
        seen_urls = {
            str(item["url"])
            for section in get_settings_menu(request)
            for item in section["items"]
        }
        self.assertTrue(expected_urls.issubset(seen_urls))

    def test_settings_pages_require_their_view_permission(self):
        self.client.force_login(self.user)
        session = self.client.session
        session["selected_company"] = str(self.company.id)
        session.save()

        for label, codename, url_name in ORG_MENU_ENTRIES:
            with self.subTest(codename=codename):
                self.user.user_permissions.clear()
                self.user = type(self.user).objects.get(pk=self.user.pk)
                self.client.force_login(self.user)

                denied = self.client.get(reverse(url_name))
                self.assertEqual(denied.status_code, 403, label)

                self.user.user_permissions.add(org_permission(codename))
                self.user = type(self.user).objects.get(pk=self.user.pk)
                self.client.force_login(self.user)

                allowed = self.client.get(reverse(url_name))
                self.assertEqual(allowed.status_code, 200, label)
