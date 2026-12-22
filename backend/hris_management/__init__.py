"""HRIS Management product identity facade.

Canonical product identity lives in :mod:`hris_management.product`.
"""

from hris_management.product import (  # noqa: F401
    API_VERSION,
    PRODUCT_NAME,
    PRODUCT_VERSION,
    __version__,
)

__all__ = ["API_VERSION", "PRODUCT_NAME", "PRODUCT_VERSION", "__version__"]
