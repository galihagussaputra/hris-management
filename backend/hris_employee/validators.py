"""File validation for employee documents (Feature G).

Validation is intentionally content-aware: an extension alone is not trusted,
so a renamed HTML or executable cannot pass as a document. The upload is read
only at its head and rewound, leaving the file usable by Django storage.
"""

from __future__ import annotations

import os

from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

MAX_EMPLOYEE_DOCUMENT_SIZE = 10 * 1024 * 1024  # 10 MB

# extension -> accepted leading signatures
_SIGNATURES = {
    ".pdf": (b"%PDF",),
    ".png": (b"\x89PNG\r\n\x1a\n",),
    ".jpg": (b"\xff\xd8\xff",),
    ".jpeg": (b"\xff\xd8\xff",),
    ".doc": (b"\xd0\xcf\x11\xe0",),
    ".xls": (b"\xd0\xcf\x11\xe0",),
    ".docx": (b"PK\x03\x04",),
    ".xlsx": (b"PK\x03\x04",),
}

ALLOWED_EMPLOYEE_DOCUMENT_EXTENSIONS = tuple(sorted(_SIGNATURES))


def _extension(name: str) -> str:
    return os.path.splitext(os.path.basename(name or ""))[1].lower()


def validate_employee_document_file(file):
    """Validate size, extension and leading signature of an uploaded file.

    Raises ``django.core.exceptions.ValidationError`` keyed on ``document`` so
    forms and DRF serializers can surface the message on the file field.
    """
    if file is None:
        raise ValidationError({"document": _("A document file is required.")})

    name = getattr(file, "name", "") or ""
    extension = _extension(name)
    if extension not in _SIGNATURES:
        raise ValidationError(
            {
                "document": _(
                    "Unsupported file type. Allowed: {types}."
                ).format(types=", ".join(ALLOWED_EMPLOYEE_DOCUMENT_EXTENSIONS))
            }
        )

    size = getattr(file, "size", None)
    if size is not None and size > MAX_EMPLOYEE_DOCUMENT_SIZE:
        raise ValidationError(
            {"document": _("The document must be 10 MB or smaller.")}
        )
    if size == 0:
        raise ValidationError({"document": _("The document file is empty.")})

    try:
        file.seek(0)
        head = file.read(16)
    except Exception:
        raise ValidationError({"document": _("The document could not be read.")})
    finally:
        try:
            file.seek(0)
        except Exception:
            pass

    signatures = _SIGNATURES[extension]
    if not any(head.startswith(signature) for signature in signatures):
        raise ValidationError(
            {
                "document": _(
                    "The file content does not match its {extension} extension."
                ).format(extension=extension)
            }
        )
    return file
