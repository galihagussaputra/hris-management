"""
The API must be reachable under an explicit version, and the old path must keep
working.

There was no versioning at all -- every endpoint lived at /api/<app>/ -- so any
breaking change silently broke integrators with no way to pin. /api/v1/ is now
the path to build against; /api/ stays as a deprecated alias because removing it
would be exactly the breaking change this is meant to prevent.
"""

from django.test import TestCase
from django.urls import resolve
from rest_framework import permissions
from rest_framework.test import APIClient

from horilla.testkit import make_user

SCHEMA_URL = "/api/v1/swagger.json/"
PASSWORD = "secret123"


def use_admin_only_schema_view():
    """Apply the documented DEBUG=False shape to the resolved schema view.

    horilla_api.urls builds schema_view at import time, so overriding
    settings.DEBUG (or reloading the module, whose URL callbacks Django 5 keeps
    cached) cannot change an already-started process. Patch the resolved view
    class instead and let the caller restore it. Production code is untouched.
    """
    view = resolve(SCHEMA_URL).func.cls
    original = (view.permission_classes, view.public)
    view.permission_classes = (permissions.IsAdminUser,)
    view.public = False
    return view, original


def restore_schema_view(view, original):
    view.permission_classes, view.public = original


class ApiVersioningTests(TestCase):
    def test_versioned_and_legacy_paths_both_reach_the_same_endpoint(self):
        versioned = self.client.post("/api/v1/auth/login/", {})
        legacy = self.client.post("/api/auth/login/", {})

        # 400 (bad credentials payload) proves the route resolved; a 404 would
        # mean the prefix is not mounted.
        self.assertNotEqual(versioned.status_code, 404)
        self.assertNotEqual(legacy.status_code, 404)
        self.assertEqual(versioned.status_code, legacy.status_code)


class ApiSchemaTests(TestCase):
    """
    drf-yasg is wired up but nothing ever asserted on the schema, so a breaking
    API change was undetectable in CI.

    Outside DEBUG the schema is deliberately admin-only (horilla_api.urls uses
    IsAdminUser). The old test requested it anonymously, which only passed in
    local DEBUG=True development and failed under CI's DEBUG=0 environment.
    """

    def setUp(self):
        self.client = APIClient()
        # Pin the non-debug boundary regardless of the process's startup DEBUG.
        view, original = use_admin_only_schema_view()
        self.addCleanup(restore_schema_view, view, original)
        self.admin = make_user("schema_admin", password=PASSWORD, is_superuser=True)
        self.regular_user = make_user("schema_regular", password=PASSWORD)

    def test_anonymous_is_denied_schema_access(self):
        response = APIClient().get(SCHEMA_URL)

        self.assertIn(response.status_code, (401, 403), response.content)
        self.assertNotIn(b'"paths"', response.content)

    def test_authenticated_non_admin_is_denied_schema_access(self):
        self.client.force_authenticate(user=self.regular_user)

        response = self.client.get(SCHEMA_URL)

        self.assertEqual(response.status_code, 403, response.content)
        self.assertNotIn(b'"paths"', response.content)

    def test_schema_is_generated_declares_v1_and_describes_the_api(self):
        # The drf-yasg route is `swagger<format>/`, so the trailing slash matters;
        # without it Django redirects (301) rather than serving.
        self.client.force_authenticate(user=self.admin)
        response = self.client.get(SCHEMA_URL)

        self.assertEqual(response.status_code, 200, response.content)
        schema = response.json()
        self.assertEqual(schema["info"]["version"], "v1")

        # A schema that generates but describes nothing is worse than none: it
        # looks like coverage.
        self.assertTrue(schema.get("paths"), "schema declares no paths")
        matches = [p for p in schema["paths"] if p.rstrip("/").endswith("auth/login")]
        self.assertTrue(matches, "auth/login missing from the published schema")
