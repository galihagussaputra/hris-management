"""Forms for company branding administration."""

from django import forms

from .models import BrandingProfile


class BrandingProfileForm(forms.ModelForm):
    """Admin/settings form; generated fields are never user editable."""

    class Meta:
        model = BrandingProfile
        fields = (
            "company",
            "application_name",
            "logo",
            "favicon_source",
            "theme_color",
            "is_default",
        )
        widgets = {
            "application_name": forms.TextInput(attrs={"class": "oh-input w-100"}),
            "theme_color": forms.TextInput(attrs={"class": "oh-input w-100", "type": "color"}),
        }
