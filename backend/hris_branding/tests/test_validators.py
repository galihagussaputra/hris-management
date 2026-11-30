from io import BytesIO

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase
from PIL import Image

from hris_branding.validators import (
    sanitize_svg_bytes,
    validate_branding_image,
    validate_hex_color,
)


def png_bytes(size=(32, 32), color=(13, 110, 253, 255)) -> bytes:
    image = Image.new("RGBA", size, color)
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


class BrandingValidatorTests(SimpleTestCase):
    def test_valid_png_is_accepted(self):
        upload = SimpleUploadedFile("logo.png", png_bytes(), content_type="image/png")
        validate_branding_image(upload)

    def test_extension_must_match_content(self):
        upload = SimpleUploadedFile("logo.svg", png_bytes(), content_type="image/png")
        with self.assertRaises(ValidationError) as ctx:
            validate_branding_image(upload)
        self.assertEqual(ctx.exception.code, "content_mismatch")

    def test_script_in_svg_is_rejected(self):
        svg = (
            b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10">'
            b"<script>alert(1)</script></svg>"
        )
        with self.assertRaises(ValidationError) as ctx:
            sanitize_svg_bytes(svg)
        self.assertEqual(ctx.exception.code, "svg_element")

    def test_external_reference_in_svg_is_rejected(self):
        svg = (
            b'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink">'
            b'<image xlink:href="https://example.com/x.png"/></svg>'
        )
        with self.assertRaises(ValidationError) as ctx:
            sanitize_svg_bytes(svg)
        self.assertEqual(ctx.exception.code, "svg_element")

    def test_event_handler_in_svg_is_rejected(self):
        svg = (
            b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10">'
            b'<rect width="10" height="10" onload="alert(1)"/></svg>'
        )
        with self.assertRaises(ValidationError) as ctx:
            sanitize_svg_bytes(svg)
        self.assertEqual(ctx.exception.code, "svg_attribute")

    def test_entity_declaration_is_rejected(self):
        svg = b'<!DOCTYPE svg [<!ENTITY x "x">]><svg xmlns="http://www.w3.org/2000/svg"/>'
        with self.assertRaises(ValidationError) as ctx:
            sanitize_svg_bytes(svg)
        self.assertEqual(ctx.exception.code, "svg_entity")

    def test_safe_svg_is_canonicalized(self):
        svg = (
            b'<?xml version="1.0"?>'
            b'<svg viewBox="0 0 16 16"><rect width="16" height="16" fill="#0d6efd"/></svg>'
        )
        result = sanitize_svg_bytes(svg)
        self.assertIn(b"http://www.w3.org/2000/svg", result)
        self.assertNotIn(b"<?xml", result)

    def test_theme_color_is_restricted_to_hex(self):
        validate_hex_color("#0d6efd")
        with self.assertRaises(ValidationError) as ctx:
            validate_hex_color("javascript:red")
        self.assertEqual(ctx.exception.code, "invalid_color")
