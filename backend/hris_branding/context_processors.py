"""Single context processor for dynamic company branding.

Added to ``TEMPLATES`` from the first-party ``local_settings.py``. Templates
read ``hris_branding.*`` only through the shared include, so no template owns
a favicon URL or theme colour.
"""

from __future__ import annotations

from .services import branding_for_request


def branding(request):
    """Expose the resolved branding payload and override the legacy title name."""

    view = branding_for_request(request)
    return {
        "hris_branding": view,
        # Upstream templates use this legacy variable in <title>. Keeping it
        # sourced from the same service avoids a competing branding value.
        "white_label_company_name": view.application_name,
    }
