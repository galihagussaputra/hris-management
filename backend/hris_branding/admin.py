"""Django admin integration for company branding."""

from django.contrib import admin, messages
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import path, reverse
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from .forms import BrandingProfileForm
from .models import BrandingProfile
from .services import build_view


@admin.register(BrandingProfile)
class BrandingProfileAdmin(admin.ModelAdmin):
    """Admin with preview and reset actions for safe branding operations."""

    form = BrandingProfileForm
    list_display = ("__str__", "application_name", "theme_color", "is_default", "version", "updated_at")
    list_filter = ("is_default",)
    search_fields = ("application_name", "company__company")
    readonly_fields = ("version", "created_at", "updated_at", "updated_by")

    def get_urls(self):
        custom = [
            path(
                "<int:pk>/preview/",
                self.admin_site.admin_view(self.preview_view),
                name="hris_branding_brandingprofile_preview",
            ),
            path(
                "<int:pk>/reset/",
                self.admin_site.admin_view(self.reset_view),
                name="hris_branding_brandingprofile_reset",
            ),
        ]
        return custom + super().get_urls()

    def preview_view(self, request, pk):
        if not self.has_change_permission(request):
            messages.error(request, _("You do not have permission to preview branding."))
            return redirect("admin:index")
        profile = get_object_or_404(BrandingProfile, pk=pk)
        return render(
            request,
            "admin/hris_branding/brandingprofile/preview.html",
            {
                "opts": self.model._meta,
                "original": profile,
                "branding": build_view(profile, request=request),
                "title": _("Branding preview"),
            },
        )

    @require_POST
    def reset_view(self, request, pk):
        if not self.has_change_permission(request):
            messages.error(request, _("You do not have permission to reset branding."))
            return redirect("admin:index")
        profile = get_object_or_404(BrandingProfile, pk=pk)
        profile.updated_by = request.user
        profile.reset_to_default()
        self.message_user(request, _("Company branding reset to defaults."), messages.SUCCESS)
        return redirect(
            reverse("admin:hris_branding_brandingprofile_change", args=[profile.pk])
        )
