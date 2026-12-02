"""Targeted tests for Phase 3A Feature 5: explicit organization permissions."""

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser, Permission
from django.test import TestCase

from hris_organization.permissions import (
    ORG_FULL_PERMISSIONS,
    ORG_PERMISSIONS,
    ORG_PERMISSION_ACTIONS,
    ORG_PERMISSION_MODELS,
    has_org_permission,
)


class OrganizationPermissionTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user(
            username="org-user", password="test-password"
        )
        self.other = User.objects.create_user(
            username="org-other", password="test-password"
        )

    def test_default_permissions_exist_for_every_public_model(self):
        existing = set(
            Permission.objects.filter(
                content_type__app_label="hris_organization"
            ).values_list("codename", flat=True)
        )
        for model in ORG_PERMISSION_MODELS:
            for codename in ORG_PERMISSIONS[model]:
                self.assertIn(codename, existing)

    def test_new_users_have_no_org_permissions(self):
        for model in ORG_PERMISSION_MODELS:
            for action in ORG_PERMISSION_ACTIONS:
                self.assertFalse(has_org_permission(self.user, model, action))

    def test_explicit_grant_is_isolated(self):
        permission = Permission.objects.get(
            content_type__app_label="hris_organization",
            codename="view_section",
        )
        self.user.user_permissions.add(permission)
        self.user = type(self.user).objects.get(pk=self.user.pk)

        self.assertTrue(has_org_permission(self.user, "section", "view"))
        self.assertFalse(has_org_permission(self.user, "section", "change"))
        self.assertFalse(has_org_permission(self.user, "group", "view"))
        self.assertFalse(has_org_permission(self.other, "section", "view"))

    def test_superuser_has_all_org_permissions(self):
        superuser = get_user_model().objects.create_superuser(
            username="org-super", password="test-password"
        )
        for model in ORG_PERMISSION_MODELS:
            for action in ORG_PERMISSION_ACTIONS:
                self.assertTrue(has_org_permission(superuser, model, action))

    def test_anonymous_user_has_no_org_permissions(self):
        for model in ORG_PERMISSION_MODELS:
            for action in ORG_PERMISSION_ACTIONS:
                self.assertFalse(has_org_permission(AnonymousUser(), model, action))

    def test_unknown_model_or_action_rejected(self):
        with self.assertRaises(ValueError):
            has_org_permission(self.user, "unknown", "view")
        with self.assertRaises(ValueError):
            has_org_permission(self.user, "section", "publish")

    def test_full_permission_names_are_namespaced(self):
        for model, codenames in ORG_FULL_PERMISSIONS.items():
            for full_name in codenames:
                self.assertTrue(full_name.startswith("hris_organization."))
                self.assertIn(full_name.split(".", 1)[1], ORG_PERMISSIONS[model])
