"""Settings UI for company branding."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from .forms import BrandingProfileForm
from .models import BrandingProfile
from .services import build_view, default_application_name, default_theme_color, resolve_profile


def _profile_for_settings(request):
    profile = resolve_profile(request)
    if profile is None:
        profile = BrandingProfile(
            application_name=default_application_name(),
            theme_color=default_theme_color(),
            is_default=True,
        )
        profile.save()
    return profile


@login_required
@permission_required("hris_branding.change_brandingprofile", raise_exception=True)
def branding_settings(request):
    """Upload, preview and reset branding from Settings → Company Branding."""

    profile = _profile_for_settings(request)
    if request.method == "POST":
        form = BrandingProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            profile = form.save(commit=False)
            profile.updated_by = request.user
            profile.save()
            messages.success(request, _("Company branding updated."))
            return redirect("hris-branding-settings")
    else:
        form = BrandingProfileForm(instance=profile)

    return render(
        request,
        "hris_branding/branding_settings.html",
        {
            "form": form,
            "branding": build_view(profile, request=request),
            "profile": profile,
        },
    )


@require_POST
@login_required
@permission_required("hris_branding.change_brandingprofile", raise_exception=True)
def branding_reset(request, pk):
    """Clear uploads and restore the safe default branding."""

    profile = BrandingProfile.objects.filter(pk=pk).first()
    if profile is None:
        messages.error(request, _("Branding profile not found."))
        return redirect("hris-branding-settings")
    profile.updated_by = request.user
    profile.reset_to_default()
    messages.success(request, _("Company branding reset to defaults."))
    return redirect(reverse("hris-branding-settings"))
