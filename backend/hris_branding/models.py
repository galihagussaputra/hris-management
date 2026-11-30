"""First-party company branding profile.

Upstream Horilla stores a ``Company.icon`` and uses it as both logo and
favicon, with duplicated markup in many templates. This model is the
first-party source of truth for application/company identity, safe uploads and
generated favicon variants. Upstream models and migrations are untouched.
"""

from __future__ import annotations

from uuid import uuid4

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Q
from django.utils.translation import gettext_lazy as _

from .services import (
    GENERATED_FIELDS,
    apply_branding_assets,
    clear_branding_assets,
    default_application_name,
    default_theme_color,
)
from .validators import validate_branding_image, validate_hex_color


def branding_upload_path(instance, filename: str) -> str:
    """Store branding uploads outside upstream media folders."""

    safe_name = filename.replace("\\", "/").rsplit("/", 1)[-1]
    safe_name = "".join(char for char in safe_name if char.isalnum() or char in "._-") or "asset"
    return f"hris_branding/{uuid4().hex}/{safe_name}"


class BrandingProfile(models.Model):
    """Branding configuration for one company, or the global default.

    A profile with ``company=None`` and ``is_default=True`` is the fallback for
    login, error pages and requests with no company context. At most one
    profile can be the default; the constraint is enforced in the database.
    """

    company = models.OneToOneField(
        "base.Company",
        on_delete=models.CASCADE,
        related_name="hris_branding_profile",
        null=True,
        blank=True,
        verbose_name=_("Company"),
    )
    application_name = models.CharField(
        max_length=100,
        default=default_application_name,
        verbose_name=_("Application name"),
        help_text=_("Shown in the browser title and the public API payload."),
    )
    logo = models.FileField(
        upload_to=branding_upload_path,
        validators=[validate_branding_image],
        null=True,
        blank=True,
        verbose_name=_("Logo"),
    )
    favicon_source = models.FileField(
        upload_to=branding_upload_path,
        validators=[validate_branding_image],
        null=True,
        blank=True,
        verbose_name=_("Favicon source"),
        help_text=_("PNG, ICO or sanitized SVG. 16/32/48 px variants are generated."),
    )
    favicon_16 = models.FileField(upload_to=branding_upload_path, blank=True, editable=False)
    favicon_32 = models.FileField(upload_to=branding_upload_path, blank=True, editable=False)
    favicon_48 = models.FileField(upload_to=branding_upload_path, blank=True, editable=False)
    favicon_ico = models.FileField(upload_to=branding_upload_path, blank=True, editable=False)
    apple_touch_icon = models.FileField(
        upload_to=branding_upload_path, blank=True, editable=False
    )
    theme_color = models.CharField(
        max_length=7,
        default=default_theme_color,
        validators=[validate_hex_color],
        verbose_name=_("Theme color"),
        help_text=_("Browser UI colour in #RRGGBB format."),
    )
    is_default = models.BooleanField(default=False, verbose_name=_("Use as default"))
    version = models.PositiveIntegerField(default=1, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        editable=False,
        related_name="hris_branding_updates",
    )

    class Meta:
        verbose_name = _("Company branding")
        verbose_name_plural = _("Company branding")
        constraints = [
            models.UniqueConstraint(
                fields=["is_default"],
                condition=Q(is_default=True),
                name="hris_branding_single_default",
            )
        ]

    def __str__(self) -> str:
        return self.company.company if self.company else self.application_name

    def clean(self) -> None:
        if not self.application_name:
            self.application_name = default_application_name()
        if not self.theme_color:
            self.theme_color = default_theme_color()

    def _changed_fields(self, previous) -> set[str]:
        if previous is None:
            return {"__new__"}

        fields = {
            "application_name",
            "company",
            "logo",
            "favicon_source",
            "theme_color",
        }
        changed = set()
        for name in fields:
            current = getattr(self, name)
            old = getattr(previous, name)
            if name in {"logo", "favicon_source"}:
                current_value = getattr(current, "name", "") or ""
                old_value = getattr(old, "name", "") or ""
            elif name == "company":
                current_value = current.pk if current else None
                old_value = old.pk if old else None
            else:
                current_value, old_value = current, old
            if current_value != old_value:
                changed.add(name)
        return changed

    def save(self, *args, **kwargs) -> None:
        """Validate, generate variants, version assets and enforce one default."""

        self.full_clean(validate_unique=False)
        previous = None
        if self.pk:
            previous = type(self).objects.filter(pk=self.pk).first()
        changed = self._changed_fields(previous)

        if any(name in changed for name in {"logo", "favicon_source", "application_name", "theme_color"}):
            apply_branding_assets(self, previous)
        elif previous is None:
            apply_branding_assets(self, previous)

        self.version = previous.version + 1 if previous and changed else (previous.version if previous else 1)

        if self.is_default:
            type(self).objects.filter(is_default=True).exclude(pk=self.pk).update(
                is_default=False, version=F("version") + 1
            )
        elif not type(self).objects.exclude(pk=self.pk).exists():
            self.is_default = True

        super().save(*args, **kwargs)

    def delete(self, using=None, keep_parents=False):
        stored_files = []
        for field_name in ("logo", "favicon_source", *GENERATED_FIELDS):
            field = getattr(self, field_name)
            if field.name:
                stored_files.append((field.storage, field.name))
        result = super().delete(using=using, keep_parents=keep_parents)
        for storage, name in stored_files:
            try:
                storage.delete(name)
            except Exception:
                pass
        return result

    def reset_to_default(self) -> None:
        """Clear uploaded assets and restore safe defaults."""

        from .services import reset_profile

        reset_profile(self)
        self.save()
