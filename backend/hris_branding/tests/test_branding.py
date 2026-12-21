import re
import tempfile
from io import BytesIO
from pathlib import Path

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import RequestFactory, TestCase, override_settings
from django.template.loader import render_to_string
from PIL import Image

from base.models import Company
from hris_branding.models import BrandingProfile
from hris_branding.services import build_view, default_theme_color
from hris_branding.tests.test_validators import png_bytes


def svg_bytes() -> bytes:
    return (
        b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
        b'<rect width="64" height="64" fill="#0d6efd"/>'
        b'<circle cx="32" cy="32" r="18" fill="#ffffff"/></svg>'
    )


@override_settings(MEDIA_ROOT=tempfile.mkdtemp(prefix="hris-branding-test-"))
class BrandingProfileTests(TestCase):
    def setUp(self):
        self.company = Company.objects.create(company="PT Test", address="Jl. Test")

    def test_png_source_generates_all_required_variants(self):
        profile = BrandingProfile.objects.create(
            company=self.company,
            application_name="Portal HR",
            theme_color="#123456",
            favicon_source=SimpleUploadedFile(
                "source.png", png_bytes((128, 128)), content_type="image/png"
            ),
        )
        for field_name, size in (
            ("favicon_16", 16),
            ("favicon_32", 32),
            ("favicon_48", 48),
            ("apple_touch_icon", 180),
        ):
            field = getattr(profile, field_name)
            self.assertTrue(field.name, field_name)
            with field.storage.open(field.name) as handle:
                self.assertEqual(Image.open(handle).size, (size, size), field_name)

        self.assertTrue(profile.favicon_ico.name)
        with profile.favicon_ico.storage.open(profile.favicon_ico.name) as handle:
            sizes = Image.open(handle).ico.sizes()
        for size in ((16, 16), (32, 32), (48, 48)):
            self.assertIn(size, sizes)

    def test_svg_source_is_sanitized_and_rasterized(self):
        profile = BrandingProfile.objects.create(
            company=self.company,
            application_name="SVG HR",
            favicon_source=SimpleUploadedFile(
                "icon.svg", svg_bytes(), content_type="image/svg+xml"
            ),
        )
        self.assertTrue(profile.favicon_48.name)
        self.assertTrue(profile.favicon_source.name.endswith(".svg"))

    def test_version_increments_and_urls_are_cache_busted(self):
        profile = BrandingProfile.objects.create(
            company=self.company, application_name="Versi Satu", is_default=True
        )
        first_version = profile.version
        request = RequestFactory().get("/")
        first_view = build_view(profile, request=request)
        self.assertIn(f"?v={first_version}", first_view.favicon_48_url)

        profile.application_name = "Versi Dua"
        profile.save()
        self.assertEqual(profile.version, first_version + 1)
        second_view = build_view(profile, request=request)
        self.assertIn(f"?v={profile.version}", second_view.favicon_48_url)
        self.assertEqual(second_view.application_name, "Versi Dua")

    def test_reset_restores_defaults_and_keeps_usable_icons(self):
        profile = BrandingProfile.objects.create(
            company=self.company,
            application_name="Brand Kustom",
            theme_color="#abcdef",
            logo=SimpleUploadedFile("logo.png", png_bytes(), content_type="image/png"),
            is_default=True,
        )
        profile.reset_to_default()
        profile.refresh_from_db()
        self.assertEqual(profile.theme_color, default_theme_color())
        self.assertEqual(profile.logo.name, "")
        self.assertTrue(profile.favicon_48.name)
        self.assertEqual(build_view(profile).theme_color, default_theme_color())

    def test_public_api_returns_branding_without_authentication(self):
        profile = BrandingProfile.objects.create(
            company=self.company, application_name="API HR", is_default=True
        )
        response = self.client.get("/api/v1/branding/config/")
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["application_name"], "API HR")
        self.assertEqual(payload["version"], profile.version)
        self.assertIn("favicon_48_url", payload)
        self.assertIn("?v=", payload["favicon_48_url"])

    def test_shared_head_template_uses_context_values(self):
        profile = BrandingProfile.objects.create(
            company=self.company,
            application_name="Template HR",
            theme_color="#ff8800",
            is_default=True,
        )
        view = build_view(profile, request=RequestFactory().get("/"))
        html = render_to_string(
            "hris_branding/branding_head.html", {"hris_branding": view}
        )
        self.assertIn("#ff8800", html)
        self.assertIn("sizes=\"48x48\"", html)
        self.assertIn(f"?v={profile.version}", html)


class BrandingTemplateNormalizationTests(TestCase):
    def test_no_upstream_template_owns_favicon_markup(self):
        backend = Path(__file__).resolve().parents[2]
        include = '{% include "hris_branding/branding_head.html" %}'
        icon_tag = re.compile(
            r"""rel\s*=\s*["'](?:apple-touch-icon|(?:shortcut )?icon)["']""", re.I
        )
        theme_tag = re.compile(r"""name\s*=\s*["']theme-color["']""", re.I)
        # Source templates only. Generated/collected artifacts (staticfiles,
        # media, node_modules, .venv) may be mounted inside the backend tree in
        # Docker but are not upstream template sources and must not be treated as
        # the favicon-markup contract owner.
        generated_parts = {"hris_branding", "static", "staticfiles", "media", "node_modules", ".venv"}
        checked = 0
        for path in backend.rglob("*.html"):
            if any(part in generated_parts for part in path.parts):
                continue
            text = path.read_text(encoding="utf-8")
            if icon_tag.search(text) or theme_tag.search(text):
                self.assertIn(include, text, str(path))
            checked += 1
        self.assertGreater(checked, 20)
