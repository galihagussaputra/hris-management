"""
Production security gates and Django secure defaults.

The explicit HORILLA_ENV mode is authoritative; DEBUG is only a fallback when
the mode is unset. Test mode stays test mode even with DEBUG=False (CI runs
that way), while an unset, development-with-DEBUG=False, or unrecognised mode
fails closed to production so DEBUG alone cannot disable production gates.
"""

from django.core.exceptions import ImproperlyConfigured

# Known insecure values shipped in examples / historical defaults.
INSECURE_SECRET_KEYS = frozenset(
    {
        "django-insecure-default-key",
        "dev-secret-key-change-in-production",
        "change-me",
        "django-insecure-j8op9)1q8$1&0^s&p*_0%d#pr@w9qj@1o=3#@d=a(^@9@zd@%j",
    }
)

INSECURE_DB_INIT_PASSWORDS = frozenset(
    {
        "d3f6a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d",
        "dev-init-password-change-in-production",
    }
)


DEVELOPMENT = "development"
TEST = "test"
PRODUCTION = "production"
ENVIRONMENT_MODES = frozenset({DEVELOPMENT, TEST, PRODUCTION})


def resolve_environment(horilla_env: str, debug: bool) -> str:
    """Resolve one environment mode from HORILLA_ENV, falling back to DEBUG.

    ``test`` is honoured regardless of DEBUG: CI sets DEBUG=False but must not
    inherit production-only secret requirements. ``production`` is likewise
    authoritative even when DEBUG=True, so the secure defaults still apply.
    Every other value (including an explicit development mode with DEBUG=False
    and typos such as ``staging``) is treated as production, so an operator
    cannot accidentally turn off the production gates by changing DEBUG.
    """
    value = (horilla_env or "").strip().lower()
    if value == TEST:
        return TEST
    if value == PRODUCTION:
        return PRODUCTION
    if value in (DEVELOPMENT, ""):
        return DEVELOPMENT if debug else PRODUCTION
    return PRODUCTION


def is_production_mode(debug: bool, horilla_env: str) -> bool:
    """Backwards-compatible helper used by settings and environment tests."""
    return resolve_environment(horilla_env, debug) == PRODUCTION


def validate_production_secrets(secret_key, allowed_hosts, db_init_password):
    """Raise ImproperlyConfigured when production uses unsafe defaults."""
    errors = []

    if not secret_key or secret_key in INSECURE_SECRET_KEYS:
        errors.append(
            "SECRET_KEY is missing or uses a known insecure default. "
            "Generate one with: python -c "
            '"from django.core.management.utils import get_random_secret_key; '
            'print(get_random_secret_key())"'
        )
    elif secret_key.startswith("django-insecure-") or secret_key.startswith(
        "change-me"
    ):
        errors.append(
            "SECRET_KEY still uses a placeholder value (django-insecure-* or "
            "change-me*). Set a unique SECRET_KEY before running with DEBUG=False."
        )

    hosts = list(allowed_hosts or [])
    if not hosts or hosts == ["*"] or set(hosts) == {"*"}:
        errors.append(
            "ALLOWED_HOSTS must be set to your real hostnames in production "
            '(not "*" or empty).'
        )

    if not db_init_password or db_init_password in INSECURE_DB_INIT_PASSWORDS:
        errors.append(
            "DB_INIT_PASSWORD must be changed from the documented default "
            "before running in production."
        )

    if errors:
        raise ImproperlyConfigured(
            "Horilla production security check failed:\n- " + "\n- ".join(errors)
        )


def apply_secure_defaults(env, debug: bool) -> dict:
    """
    Return Django security-related settings for non-DEBUG deployments.

    SECURE_SSL_REDIRECT / HSTS stay off unless SECURE_SSL_REDIRECT=true so
    plain-HTTP Docker + nginx :80 installs keep working.
    """
    settings = {
        "SESSION_COOKIE_SECURE": True,
        "CSRF_COOKIE_SECURE": True,
        "SECURE_CONTENT_TYPE_NOSNIFF": True,
        "SECURE_REFERRER_POLICY": "strict-origin-when-cross-origin",
        "SECURE_PROXY_SSL_HEADER": ("HTTP_X_FORWARDED_PROTO", "https"),
        "SECURE_SSL_REDIRECT": env.bool("SECURE_SSL_REDIRECT", default=False),
    }
    if settings["SECURE_SSL_REDIRECT"]:
        settings["SECURE_HSTS_SECONDS"] = env.int(
            "SECURE_HSTS_SECONDS", default=31536000
        )
        settings["SECURE_HSTS_INCLUDE_SUBDOMAINS"] = True
        settings["SECURE_HSTS_PRELOAD"] = True
    return settings
