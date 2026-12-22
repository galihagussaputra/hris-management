"""Branding resolution, asset generation and centralized view models.

One service resolves the active branding profile for web requests and the
public API. It also owns the generated ICO/PNG variants so no template needs
to know how a favicon is produced or versioned.
"""

from __future__ import annotations

import io
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Optional

from django.conf import settings
from django.core.files.base import ContentFile
from PIL import Image, ImageDraw, ImageFont

from .validators import sanitize_svg_bytes

PNG_SIZES = (16, 32, 48)
APPLE_TOUCH_SIZE = 180
GENERATED_FIELDS = ("favicon_16", "favicon_32", "favicon_48", "favicon_ico", "apple_touch_icon")


@dataclass(frozen=True)
class BrandingView:
    """Template/API-safe branding values. No model instances or file objects."""

    application_name: str
    company_name: str
    logo_url: str
    favicon_16_url: str
    favicon_32_url: str
    favicon_48_url: str
    favicon_ico_url: str
    apple_touch_icon_url: str
    theme_color: str
    version: int

    def as_dict(self) -> dict:
        return asdict(self)


def default_application_name() -> str:
    return getattr(settings, "HRIS_BRANDING_DEFAULT_NAME", "HRIS Management")


def default_theme_color() -> str:
    return getattr(settings, "HRIS_BRANDING_DEFAULT_COLOR", "#0d6efd")


def _read_file(field) -> bytes:
    if not field or not getattr(field, "name", ""):
        return b""
    try:
        field.seek(0)
    except (AttributeError, OSError, ValueError):
        pass
    data = field.read()
    try:
        field.seek(0)
    except (AttributeError, OSError, ValueError):
        pass
    return data


def _asset_url(field, version: int, request=None, absolute: bool = False) -> str:
    if not field or not getattr(field, "name", ""):
        return ""
    url = field.url
    if not url or url.endswith("/404/"):
        return ""
    if absolute and request is not None:
        url = request.build_absolute_uri(url)
    separator = "&" if "?" in url else "?"
    return f"{url}{separator}v={int(version or 1)}"


def _static_url(path: str, request=None, absolute: bool = False) -> str:
    from django.templatetags.static import static

    url = static(path)
    if absolute and request is not None:
        url = request.build_absolute_uri(url)
    return url


def _color_tuple(color, opacity: float = 1.0):
    """Convert a reportlab Color (or CSS colour string) to an RGBA tuple."""

    if color is None:
        return None
    if isinstance(color, str):
        value = color.strip().lstrip("#")
        if len(value) == 6:
            try:
                red, green, blue = (int(value[i : i + 2], 16) for i in (0, 2, 4))
                return (red, green, blue, int(255 * opacity))
            except ValueError:
                return None
        return None
    alpha = float(getattr(color, "alpha", 1.0)) * opacity
    return (
        int(float(getattr(color, "red", 0.0)) * 255),
        int(float(getattr(color, "green", 0.0)) * 255),
        int(float(getattr(color, "blue", 0.0)) * 255),
        int(max(0.0, min(1.0, alpha)) * 255),
    )


def _compose(outer, inner):
    """Compose two 2D affine transforms."""

    a1, b1, c1, d1, e1, f1 = outer
    a2, b2, c2, d2, e2, f2 = inner
    return (
        a1 * a2 + c1 * b2,
        b1 * a2 + d1 * b2,
        a1 * c2 + c1 * d2,
        b1 * c2 + d1 * d2,
        a1 * e2 + c1 * f2 + e1,
        b1 * e2 + d1 * f2 + f1,
    )


def _render_svg(data: bytes) -> Optional[Image.Image]:
    """Rasterize the small sanitized SVG subset with Pillow.

    reportlab's SVG parser is used for structure only; its Cairo renderPM
    backend is an optional native dependency and is deliberately not required.
    """

    try:
        from reportlab.graphics.shapes import (
            Circle,
            Ellipse,
            Line,
            Path,
            Polygon,
            PolyLine,
            Rect,
        )
        from svglib.svglib import svg2rlg

        drawing = svg2rlg(io.BytesIO(data))
        if drawing is None or not getattr(drawing, "width", 0) or not getattr(drawing, "height", 0):
            return None
        width = max(int(drawing.width), 1)
        height = max(int(drawing.height), 1)
        size = max(width, height)
        canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(canvas)
        sx, sy = size / width, size / height

        def point(matrix, x, y):
            a, b, c, d, e, f = matrix
            px, py = a * x + c * y + e, b * x + d * y + f
            return (px * sx, size - py * sy)

        def walk(node, matrix=(1, 0, 0, 1, 0, 0)):
            if hasattr(node, "contents"):
                child_matrix = _compose(matrix, tuple(getattr(node, "transform", None) or (1, 0, 0, 1, 0, 0)))
                for child in node.contents:
                    walk(child, child_matrix)
                return

            fill = _color_tuple(getattr(node, "fillColor", None))
            stroke = _color_tuple(getattr(node, "strokeColor", None))
            stroke_width = max(1, int(float(getattr(node, "strokeWidth", 1) or 1) * min(sx, sy)))
            opacity = float(getattr(node, "opacity", 1) or 1)

            if isinstance(node, Rect):
                box = [point(matrix, node.x, node.y), point(matrix, node.x + node.width, node.y + node.height)]
                draw.rectangle(box, fill=fill, outline=stroke, width=stroke_width if stroke else 1)
            elif isinstance(node, Circle):
                box = [
                    point(matrix, node.cx - node.r, node.cy - node.r),
                    point(matrix, node.cx + node.r, node.cy + node.r),
                ]
                draw.ellipse(box, fill=fill, outline=stroke, width=stroke_width if stroke else 1)
            elif isinstance(node, Ellipse):
                box = [
                    point(matrix, node.cx - node.rx, node.cy - node.ry),
                    point(matrix, node.cx + node.rx, node.cy + node.ry),
                ]
                draw.ellipse(box, fill=fill, outline=stroke, width=stroke_width if stroke else 1)
            elif isinstance(node, Line):
                draw.line([point(matrix, node.x1, node.y1), point(matrix, node.x2, node.y2)], fill=stroke or fill, width=stroke_width)
            elif isinstance(node, (PolyLine, Polygon, Path)):
                points = [point(matrix, x, y) for x, y in getattr(node, "points", [])]
                if len(points) < 2:
                    return
                if fill and isinstance(node, (Polygon, Path)) and getattr(node, "autoclose", False):
                    draw.polygon(points, fill=fill)
                elif fill and isinstance(node, Polygon):
                    draw.polygon(points, fill=fill)
                else:
                    if points[0] != points[-1] and isinstance(node, (Polygon, Path)) and getattr(node, "autoclose", False):
                        points.append(points[0])
                    draw.line(points, fill=stroke or fill, width=stroke_width, joint="curve")

        walk(drawing)
        return canvas
    except Exception:
        # A sanitized SVG that the optional parser cannot understand must not
        # prevent login; asset generation falls back to an initials icon.
        return None


def _initial_image(label: str, theme_color: str) -> Image.Image:
    size = 512
    image = Image.new("RGBA", (size, size), theme_color)
    draw = ImageDraw.Draw(image)
    initials = "".join(word[0] for word in label.split()[:2]).upper() or "H"
    font = None
    for candidate in ("DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf"):
        try:
            font = ImageFont.truetype(candidate, 260)
            break
        except OSError:
            continue
    box = draw.textbbox((0, 0), initials, font=font)
    x = (size - (box[2] - box[0])) / 2 - box[0]
    y = (size - (box[3] - box[1])) / 2 - box[1]
    draw.text((x, y), initials, fill="white", font=font)
    return image


def _load_source(profile) -> Optional[Image.Image]:
    field = profile.favicon_source or profile.logo
    data = _read_file(field)
    if not data:
        return None
    name = (getattr(field, "name", "") or "").lower()
    if name.endswith(".svg"):
        return _render_svg(sanitize_svg_bytes(data))
    try:
        with Image.open(io.BytesIO(data)) as image:
            return image.convert("RGBA")
    except Exception:
        return None


def _fit_square(source: Image.Image, size: int, theme_color: str) -> Image.Image:
    background = Image.new("RGBA", (size, size), theme_color)
    source = source.copy()
    source.thumbnail((int(size * 0.88), int(size * 0.88)), Image.Resampling.LANCZOS)
    offset = ((size - source.width) // 2, (size - source.height) // 2)
    background.alpha_composite(source, offset)
    return background


def build_asset_files(profile) -> dict[str, tuple[str, bytes]]:
    """Return generated branding files keyed by model field name."""

    theme_color = profile.theme_color or default_theme_color()
    source = _load_source(profile)
    if source is None:
        source = _initial_image(profile.application_name or default_application_name(), theme_color)

    assets: dict[str, tuple[str, bytes]] = {}
    for size in PNG_SIZES:
        image = _fit_square(source, size, theme_color)
        buffer = io.BytesIO()
        image.save(buffer, format="PNG", optimize=True)
        assets[f"favicon_{size}"] = (f"favicon-{size}x{size}.png", buffer.getvalue())

    apple = _fit_square(source, APPLE_TOUCH_SIZE, theme_color)
    buffer = io.BytesIO()
    apple.save(buffer, format="PNG", optimize=True)
    assets["apple_touch_icon"] = (f"apple-touch-icon-{APPLE_TOUCH_SIZE}x{APPLE_TOUCH_SIZE}.png", buffer.getvalue())

    ico_images = [_fit_square(source, size, theme_color) for size in PNG_SIZES]
    buffer = io.BytesIO()
    # ICO downscales from the largest frame; starting from 16px would drop
    # the 32px and 48px frames entirely.
    ico_images[-1].save(
        buffer,
        format="ICO",
        sizes=[(16, 16), (32, 32), (48, 48)],
    )
    assets["favicon_ico"] = ("favicon.ico", buffer.getvalue())
    return assets


def apply_branding_assets(profile, previous=None) -> None:
    """Generate variants and replace old files only after successful output."""

    assets = build_asset_files(profile)
    for field_name in GENERATED_FIELDS:
        field = getattr(profile, field_name)
        old_name = getattr(previous, field_name).name if previous else field.name
        if field_name in assets:
            filename, data = assets[field_name]
            field.save(filename, ContentFile(data), save=False)
        else:
            field.name = ""
        if old_name and old_name != field.name:
            try:
                field.storage.delete(old_name)
            except Exception:
                pass


def clear_branding_assets(profile) -> None:
    """Remove uploaded and generated files for a reset operation."""

    from django.db.models import FileField

    for field in profile._meta.fields:
        if not isinstance(field, FileField):
            continue
        file_field = getattr(profile, field.name)
        if file_field.name:
            file_field.delete(save=False)
        else:
            file_field.name = ""


def resolve_company(request):
    """Best-effort company resolution for web and API requests."""

    from base.models import Company

    session = getattr(request, "session", None) if request else None
    selected = session.get("selected_company") if session else None
    if selected and selected != "all":
        try:
            company = Company.objects.filter(pk=int(selected)).first()
            if company:
                return company
        except (TypeError, ValueError):
            pass

    user = getattr(request, "user", None)
    if user is not None and getattr(user, "is_authenticated", False):
        employee = getattr(user, "employee_get", None)
        company = getattr(getattr(employee, "employee_work_info", None), "company_id", None)
        if company:
            return company

    return Company.objects.filter(hq=True).last() or Company.objects.order_by("pk").first()


def resolve_profile(request):
    """Return the active first-party branding profile, or ``None``."""

    from .models import BrandingProfile

    company = resolve_company(request)
    if company is not None:
        profile = BrandingProfile.objects.filter(company=company).first()
        if profile:
            return profile
    return (
        BrandingProfile.objects.filter(is_default=True).first()
        or BrandingProfile.objects.order_by("pk").first()
    )


def build_view(profile=None, request=None, absolute: bool = False) -> BrandingView:
    """Build the single branding payload used by templates and the API."""

    company = resolve_company(request)
    application_name = (
        profile.application_name if profile else default_application_name()
    ) or default_application_name()
    theme_color = (profile.theme_color if profile else "") or default_theme_color()
    version = int(getattr(profile, "version", 1) or 1)

    logo = getattr(profile, "logo", None) if profile else None
    if not logo or not getattr(logo, "name", ""):
        logo = getattr(company, "icon", None) if company else None

    static_root = "hris_branding/favicon-48x48.png"
    static_prefix = "hris_branding/"
    return BrandingView(
        application_name=application_name,
        company_name=getattr(company, "company", "") or "",
        logo_url=_asset_url(logo, version, request, absolute),
        favicon_16_url=_asset_url(getattr(profile, "favicon_16", None), version, request, absolute)
        if profile
        else _static_url("favicons/favicon-16x16.png", request, absolute),
        favicon_32_url=_asset_url(getattr(profile, "favicon_32", None), version, request, absolute)
        if profile
        else _static_url("favicons/favicon-32x32.png", request, absolute),
        favicon_48_url=_asset_url(getattr(profile, "favicon_48", None), version, request, absolute)
        if profile
        else _static_url(static_root, request, absolute),
        favicon_ico_url=_asset_url(getattr(profile, "favicon_ico", None), version, request, absolute)
        if profile
        else _static_url("favicons/favicon.ico", request, absolute),
        apple_touch_icon_url=_asset_url(getattr(profile, "apple_touch_icon", None), version, request, absolute)
        if profile
        else _static_url("favicons/apple-touch-icon.png", request, absolute),
        theme_color=theme_color,
        version=version,
    )


def branding_for_request(request) -> BrandingView:
    """Resolve and build in one call for the context processor and API."""

    return build_view(resolve_profile(request), request=request)


def reset_profile(profile) -> None:
    """Restore upstream-safe defaults, clearing all uploaded assets."""

    clear_branding_assets(profile)
    profile.application_name = default_application_name()
    profile.logo.name = ""
    profile.favicon_source.name = ""
    profile.theme_color = default_theme_color()
    profile.is_default = True
