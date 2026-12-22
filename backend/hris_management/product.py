"""Single source of truth for HRIS Management product identity.

This module is the canonical product metadata source for HRIS Management.
Legacy ``horilla.__version__`` re-exports ``__version__`` and ``API_VERSION``
for backward compatibility; internal Horilla package names remain unchanged.
"""

PRODUCT_NAME = "HRIS Management"
PRODUCT_VERSION = "1.0.0"

# Backward-compatible alias used by existing internal imports.
__version__ = PRODUCT_VERSION

# Contract version for unauthenticated clients. ``/health/`` advertises this
# instead of the product release: a client needs to know whether the server is a
# compatible Horilla-derived HRIS API, not which patch release it is. Bump only
# when the API contract changes in a way a client must react to.
API_VERSION = 1

__all__ = ["API_VERSION", "PRODUCT_NAME", "PRODUCT_VERSION", "__version__"]
