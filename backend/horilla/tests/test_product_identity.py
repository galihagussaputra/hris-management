from django.test import SimpleTestCase

from hris_management.product import (
    API_VERSION as CANONICAL_API_VERSION,
    PRODUCT_NAME as CANONICAL_PRODUCT_NAME,
    PRODUCT_VERSION as CANONICAL_PRODUCT_VERSION,
    __version__ as CANONICAL_VERSION,
)
from horilla.__version__ import (
    API_VERSION,
    PRODUCT_NAME,
    PRODUCT_VERSION,
    __version__,
)


class ProductIdentityFacadeTests(SimpleTestCase):
    def test_horilla_version_facade_exports_canonical_identity(self):
        self.assertEqual(__version__, CANONICAL_VERSION)
        self.assertEqual(PRODUCT_VERSION, CANONICAL_PRODUCT_VERSION)
        self.assertEqual(PRODUCT_NAME, CANONICAL_PRODUCT_NAME)
        self.assertEqual(API_VERSION, CANONICAL_API_VERSION)

    def test_product_identity_values(self):
        self.assertEqual(PRODUCT_NAME, "HRIS Management")
        self.assertEqual(PRODUCT_VERSION, "1.0.0")
        self.assertEqual(__version__, "1.0.0")
        self.assertEqual(API_VERSION, 1)
