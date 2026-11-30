"""Public serializers for the branding API."""

from rest_framework import serializers

from .services import BrandingView


class BrandingConfigSerializer(serializers.Serializer):
    """Deliberately flat, stable v1 contract for web and mobile clients."""

    application_name = serializers.CharField()
    company_name = serializers.CharField()
    logo_url = serializers.CharField(allow_blank=True)
    favicon_16_url = serializers.CharField(allow_blank=True)
    favicon_32_url = serializers.CharField(allow_blank=True)
    favicon_48_url = serializers.CharField(allow_blank=True)
    favicon_ico_url = serializers.CharField(allow_blank=True)
    apple_touch_icon_url = serializers.CharField(allow_blank=True)
    theme_color = serializers.CharField()
    version = serializers.IntegerField()

    def to_representation(self, instance: BrandingView) -> dict:
        return super().to_representation(instance.as_dict())
