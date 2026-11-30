"""Public branding endpoint used by the web shell and the mobile app."""

from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import BrandingConfigSerializer
from .services import branding_for_request


class BrandingConfigAPIView(APIView):
    """Return safe, cacheable branding values. No authentication required.

    The login screen and app cold start need branding before a token exists.
    Values are UI configuration, not authorization data.
    """

    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request, *args, **kwargs):
        payload = branding_for_request(request)
        return Response(BrandingConfigSerializer(payload).data)
