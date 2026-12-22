"""Backward-compatible Horilla version facade.

HRIS Management product identity is defined in :mod:`hris_management.product`.
This module remains the stable import path for existing internal code and
third-party integrations that import ``horilla.__version__``.
"""

from hris_management.product import (  # noqa: F401
    API_VERSION,
    PRODUCT_NAME,
    PRODUCT_VERSION,
    __version__,
)

__all__ = ["API_VERSION", "PRODUCT_NAME", "PRODUCT_VERSION", "__version__"]

