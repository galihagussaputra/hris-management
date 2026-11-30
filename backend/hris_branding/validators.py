"""Safe upload validators for first-party company branding assets.

The upstream validator in ``base.forms.validate_image`` only checks an
extension and size. Branding files are rendered in every browser tab, on the
login page and in the mobile API, so they need content inspection as well.
SVG is treated as active content: only a small declarative drawing subset is
accepted, and external references, event handlers and entity declarations are
rejected before the file is stored.
"""

from __future__ import annotations

import io
import re
import xml.etree.ElementTree as ET

from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from PIL import Image, UnidentifiedImageError

MAX_UPLOAD_BYTES = 2 * 1024 * 1024
MAX_SVG_BYTES = 256 * 1024
MAX_IMAGE_PIXELS = 20_000_000

ALLOWED_EXTENSIONS = {"png", "ico", "svg"}
ALLOWED_SVG_ELEMENTS = {
    "svg",
    "g",
    "defs",
    "title",
    "desc",
    "rect",
    "circle",
    "ellipse",
    "line",
    "polygon",
    "polyline",
    "path",
    "linearGradient",
    "radialGradient",
    "stop",
    "clipPath",
}
ALLOWED_SVG_ATTRIBUTES = {
    "id",
    "xmlns",
    "viewBox",
    "width",
    "height",
    "preserveAspectRatio",
    "x",
    "y",
    "x1",
    "y1",
    "x2",
    "y2",
    "cx",
    "cy",
    "r",
    "rx",
    "ry",
    "points",
    "d",
    "fill",
    "fill-opacity",
    "stroke",
    "stroke-width",
    "stroke-opacity",
    "stroke-linecap",
    "stroke-linejoin",
    "opacity",
    "transform",
    "gradientUnits",
    "gradientTransform",
    "offset",
    "stop-color",
    "stop-opacity",
    "clip-path",
    "clipPathUnits",
}

_HEX_COLOR = re.compile(r"^#[0-9A-Fa-f]{6}$")
_ENTITY = re.compile(r"<!\s*(DOCTYPE|ENTITY)\b", re.IGNORECASE)
_DANGEROUS_URL = re.compile(
    r"(?:https?:|file:|javascript:|data:\s*[^,]*?(?:text/html|application/javascript))",
    re.IGNORECASE,
)
_LOCAL_URL = re.compile(r"^url\(\s*['\"]?#[\w.-]+\s*['\"]?\s*\)$", re.IGNORECASE)


def _local_name(tag: str) -> str:
    """Return the XML local name, ignoring any namespace prefix."""

    return tag.rsplit("}", 1)[-1].rsplit(":", 1)[-1]


def _read_upload(value) -> bytes:
    """Read an uploaded file without leaving its cursor at EOF."""

    try:
        value.seek(0)
    except (AttributeError, OSError, ValueError):
        pass
    data = value.read()
    try:
        value.seek(0)
    except (AttributeError, OSError, ValueError):
        pass
    if not isinstance(data, bytes):
        data = str(data).encode("utf-8")
    return data


def sanitize_svg_bytes(data: bytes) -> bytes:
    """Validate an SVG and return a canonical, sanitized copy.

    Raises ``ValidationError`` rather than letting a browser decide which
    parts of the upload are executable.
    """

    if len(data) > MAX_SVG_BYTES:
        raise ValidationError(_("SVG files must be smaller than 256 KB."), code="svg_size")
    if not data.lstrip().startswith((b"<", b"\xef\xbb\xbf<")):
        raise ValidationError(
            _("The file extension does not match its content."),
            code="content_mismatch",
        )
    if b"\x00" in data:
        raise ValidationError(_("SVG files must not contain null bytes."), code="svg_null")

    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValidationError(_("SVG files must be UTF-8 encoded."), code="svg_encoding") from exc

    if _ENTITY.search(text):
        raise ValidationError(
            _("SVG doctypes and entities are not allowed."), code="svg_entity"
        )
    declaration = re.match(r"^\s*<\?xml\b[^>]*\?>", text)
    body = text[declaration.end() :] if declaration else text
    if "<![" in body or "<?" in body:
        raise ValidationError(
            _("SVG CDATA and processing instructions are not allowed."), code="svg_markup"
        )

    try:
        root = ET.fromstring(text)
    except ET.ParseError as exc:
        raise ValidationError(_("The SVG file is not valid XML."), code="svg_xml") from exc

    if _local_name(root.tag) != "svg":
        raise ValidationError(_("The file must be an SVG document."), code="svg_root")

    for element in root.iter():
        tag = _local_name(element.tag)
        if tag not in ALLOWED_SVG_ELEMENTS:
            raise ValidationError(
                _("SVG element '%(tag)s' is not allowed.") % {"tag": tag},
                code="svg_element",
            )
        for raw_name, raw_value in element.attrib.items():
            name = _local_name(raw_name)
            if name.startswith("on") or name in {"href", "style", "xmlns:xlink"}:
                raise ValidationError(
                    _("SVG attribute '%(name)s' is not allowed.")
                    % {"name": raw_name},
                    code="svg_attribute",
                )
            if name not in ALLOWED_SVG_ATTRIBUTES:
                raise ValidationError(
                    _("SVG attribute '%(name)s' is not allowed.")
                    % {"name": raw_name},
                    code="svg_attribute",
                )
            value = str(raw_value)
            if len(value) > 1024:
                raise ValidationError(_("SVG attribute values are too long."), code="svg_value")
            if _DANGEROUS_URL.search(value):
                raise ValidationError(
                    _("External URLs are not allowed in branding SVG files."),
                    code="svg_url",
                )
            if "url(" in value and not _LOCAL_URL.fullmatch(value.strip()):
                raise ValidationError(
                    _("Only internal SVG references are allowed."), code="svg_reference"
                )

    root.set("xmlns", "http://www.w3.org/2000/svg")
    return ET.tostring(root, encoding="utf-8")


def validate_hex_color(value) -> None:
    """Accept only ``#RRGGBB`` theme colors."""

    if value and not _HEX_COLOR.fullmatch(str(value)):
        raise ValidationError(
            _("Theme color must use the #RRGGBB format."), code="invalid_color"
        )


def validate_branding_image(value) -> None:
    """Validate an ICO, PNG or SVG branding upload by content, not extension."""

    filename = getattr(value, "name", "") or ""
    extension = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if extension not in ALLOWED_EXTENSIONS:
        raise ValidationError(
            _("Branding files must be PNG, ICO or SVG."), code="unsupported_extension"
        )

    data = _read_upload(value)
    if not data:
        raise ValidationError(_("The uploaded file is empty."), code="empty_file")
    if len(data) > MAX_UPLOAD_BYTES:
        raise ValidationError(_("Branding files must be smaller than 2 MB."), code="file_size")

    if extension == "svg":
        sanitize_svg_bytes(data)
        return

    try:
        with Image.open(io.BytesIO(data)) as image:
            actual_format = (image.format or "").upper()
            expected = "PNG" if extension == "png" else "ICO"
            if actual_format != expected:
                raise ValidationError(
                    _("The file extension does not match its content."),
                    code="content_mismatch",
                )
            if image.width * image.height > MAX_IMAGE_PIXELS:
                raise ValidationError(_("The image dimensions are too large."), code="image_size")
            image.verify()
    except ValidationError:
        raise
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise ValidationError(_("The image file is corrupt or unsupported."), code="corrupt") from exc
