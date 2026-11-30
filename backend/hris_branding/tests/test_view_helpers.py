"""Direct view tests using RequestFactory to avoid upstream auth middleware."""

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import RequestFactory, TestCase, override_settings
from django.contrib.messages.storage.fallback import FallbackStorage

from base.models import Company
from hris_branding.models import BrandingProfile
from hris_branding.services import default_theme_color
from hris_branding.tests.test_validators import png_bytes
from hris_branding.views import branding_reset, branding_settings


@override_settings(MEDIA_ROOT="/tmp/hris-branding-view-tests")
class BrandingViewHelperTests(TestCase):
    def setUp(self):
        self.factory = RequestFactory()
        self.company = Company.objects.create(company="PT View", address="Jl. View")
        self.user = get_user_model().objects.create_superuser(
            username="branding-view", password="test-password"
        )
        self.profile = BrandingProfile.objects.create(
            company=self.company, application_name="Portal View", is_default=True
        )

    def _request(self, method="get", path="/settings/company-branding/", data=None):
        from django.contrib.sessions.backends.db import SessionStore

        request = getattr(self.factory, method)(path, data or {})
        request.user = self.user
        request.session = SessionStore()
        request.session.create()
        setattr(request, "_messages", FallbackStorage(request))
        return request

    def test_settings_view_renders_preview(self):
        response = branding_settings(self._request())
        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        self.assertIn("Portal View", html)
        self.assertIn("Live preview", html)

    def test_reset_view_restores_defaults(self):
        self.profile.logo = SimpleUploadedFile(
            "view-logo.png", png_bytes(), content_type="image/png"
        )
        self.profile.theme_color = "#abcdef"
        self.profile.save()
        response = branding_reset(self._request("post"), self.profile.pk)
        self.assertEqual(response.status_code, 302)
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.theme_color, default_theme_color())
        self.assertFalse(self.profile.logo.name)

    def test_generated_branding_asset_is_public(self):
        # Login and mobile cold start need favicons before authentication.
        response = self.client.get(self.profile.favicon_48.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "image/png")

    def test_hidden_media_remains_protected(self):
        from pathlib import Path

        from django.conf import settings

        secret = Path(settings.MEDIA_ROOT) / ".generated_secret_key"
        secret.parent.mkdir(parents=True, exist_ok=True)
        secret.write_text("not-a-real-key", encoding="utf-8")
        response = self.client.get("/media/.generated_secret_key")
        self.assertEqual(response.status_code, 404)
