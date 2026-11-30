"""Environment-mode regression tests for Django settings loading.

CI deliberately sets ``HORILLA_ENV=test`` with ``DEBUG=0``. Before the fix,
DEBUG alone forced production validation, so CI's safe test defaults were
rejected as if they were production secrets.

Settings are imported in a clean subprocess with ``.env`` reads disabled: no
developer-specific file, no ambient process variable and no state left by an
earlier test can influence the result. Each subprocess gets only the variables
the case declares.
"""

import os
import subprocess
import sys
from pathlib import Path
from unittest import mock

from django.test import SimpleTestCase

from horilla.settings.security import (
    DEVELOPMENT,
    PRODUCTION,
    TEST,
    is_production_mode,
    resolve_environment,
)

BACKEND_DIR = Path(__file__).resolve().parents[2]

# Test-only values: deliberately not real credentials and not in the insecure
# lists in horilla.settings.security.
CI_SECRET_KEY = "ci-only-not-a-production-secret"
VALID_HOSTS = "hris.example.test"
VALID_DB_INIT_PASSWORD = "test-only-db-init-password-1234567890abcdef"
DOCUMENTED_DEFAULT_DB_INIT_PASSWORD = "d3f6a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d"

# Every variable that can change the environment decision or the security gate
# is removed from the inherited environment before a case sets its own values.
CONTROLLED_ENV_KEYS = (
    "HORILLA_ENV",
    "DEBUG",
    "SECRET_KEY",
    "ALLOWED_HOSTS",
    "CSRF_TRUSTED_ORIGINS",
    "DB_INIT_PASSWORD",
    "DATABASE_URL",
    "REDIS_URL",
    "SENTRY_DSN",
    "SECURE_SSL_REDIRECT",
    "HORILLA_TRUSTED_PROXIES",
)

SETTINGS_PROBE = """
import environ

# Never let a developer .env leak values into an isolated settings test.
environ.Env.read_env = lambda self, *args, **kwargs: None

import horilla.settings as settings

print(
    "MODE=%s DEBUG=%s PRODUCTION=%s SECURE_COOKIES=%s"
    % (
        settings.ENVIRONMENT,
        settings.DEBUG,
        settings.IS_PRODUCTION,
        getattr(settings, "SESSION_COOKIE_SECURE", None),
    )
)
"""


class EnvironmentResolutionTests(SimpleTestCase):
    """Pure, dependency-free checks of the shared environment resolver."""

    def setUp(self):
        self._environment_snapshot = dict(os.environ)

    def tearDown(self):
        self.assertEqual(
            dict(os.environ),
            self._environment_snapshot,
            "settings tests must not mutate the process environment",
        )

    def test_test_mode_wins_over_debug_in_both_directions(self):
        for debug in (True, False):
            with self.subTest(debug=debug):
                self.assertEqual(resolve_environment(TEST, debug), TEST)
                self.assertFalse(is_production_mode(debug, TEST))

    def test_development_and_unset_modes_keep_the_debug_fallback(self):
        self.assertEqual(resolve_environment(DEVELOPMENT, True), DEVELOPMENT)
        self.assertEqual(resolve_environment("", True), DEVELOPMENT)
        self.assertEqual(resolve_environment(DEVELOPMENT, False), PRODUCTION)
        self.assertEqual(resolve_environment("", False), PRODUCTION)

    def test_production_mode_is_authoritative_even_with_debug_true(self):
        self.assertEqual(resolve_environment(PRODUCTION, True), PRODUCTION)
        self.assertTrue(is_production_mode(True, PRODUCTION))

    def test_unknown_mode_fails_closed_instead_of_disabling_gates(self):
        self.assertEqual(resolve_environment("staging", True), PRODUCTION)
        self.assertEqual(resolve_environment("tset", False), PRODUCTION)
        self.assertTrue(is_production_mode(True, "staging"))

    def test_mode_is_trimmed_and_case_folded(self):
        self.assertEqual(resolve_environment("  Test \n", False), TEST)
        self.assertEqual(resolve_environment("PRODUCTION", True), PRODUCTION)

    def test_resolving_modes_does_not_touch_process_environment(self):
        with mock.patch.dict(os.environ, {"HORILLA_ENV": "production"}):
            self.assertEqual(resolve_environment(TEST, False), TEST)
        self.assertNotIn("HORILLA_ENV=production", os.environ)


class SettingsLoadingTests(SimpleTestCase):
    """Import the full settings module under explicit, isolated environments."""

    def setUp(self):
        self._environment_snapshot = dict(os.environ)

    def tearDown(self):
        self.assertEqual(
            dict(os.environ),
            self._environment_snapshot,
            "settings tests must not mutate the process environment",
        )

    def load_settings(self, **overrides):
        child_env = os.environ.copy()
        for key in CONTROLLED_ENV_KEYS:
            child_env.pop(key, None)
        child_env.update(overrides)
        return subprocess.run(
            [sys.executable, "-c", SETTINGS_PROBE],
            cwd=BACKEND_DIR,
            env=child_env,
            capture_output=True,
            text=True,
            timeout=60,
        )

    def assert_settings_mode(self, expected_mode, **overrides):
        result = self.load_settings(**overrides)
        self.assertEqual(
            result.returncode,
            0,
            "settings import failed: " + result.stderr[-2000:],
        )
        self.assertIn("MODE=%s " % expected_mode, result.stdout)
        return result.stdout

    def assert_settings_rejected(self, expected_message, **overrides):
        result = self.load_settings(**overrides)
        self.assertNotEqual(
            result.returncode,
            0,
            "insecure configuration was accepted: " + result.stdout,
        )
        self.assertIn(expected_message, result.stderr)

    def test_ci_test_mode_with_debug_false(self):
        output = self.assert_settings_mode(
            TEST,
            HORILLA_ENV="test",
            DEBUG="0",
            SECRET_KEY=CI_SECRET_KEY,
            ALLOWED_HOSTS="*",
            DB_INIT_PASSWORD=DOCUMENTED_DEFAULT_DB_INIT_PASSWORD,
        )
        self.assertIn("PRODUCTION=False", output)
        self.assertIn("SECURE_COOKIES=None", output)

    def test_test_mode_with_debug_true(self):
        self.assert_settings_mode(
            TEST,
            HORILLA_ENV="test",
            DEBUG="1",
            SECRET_KEY=CI_SECRET_KEY,
            ALLOWED_HOSTS="*",
            DB_INIT_PASSWORD=DOCUMENTED_DEFAULT_DB_INIT_PASSWORD,
        )

    def test_development_mode_keeps_existing_behavior(self):
        output = self.assert_settings_mode(
            DEVELOPMENT,
            HORILLA_ENV="development",
            DEBUG="1",
            SECRET_KEY=CI_SECRET_KEY,
            ALLOWED_HOSTS="*",
            DB_INIT_PASSWORD=DOCUMENTED_DEFAULT_DB_INIT_PASSWORD,
        )
        self.assertIn("PRODUCTION=False", output)

    def test_production_mode_with_valid_configuration_is_accepted(self):
        output = self.assert_settings_mode(
            PRODUCTION,
            HORILLA_ENV="production",
            DEBUG="0",
            SECRET_KEY=CI_SECRET_KEY,
            ALLOWED_HOSTS=VALID_HOSTS,
            DB_INIT_PASSWORD=VALID_DB_INIT_PASSWORD,
        )
        self.assertIn("PRODUCTION=True", output)
        self.assertIn("SECURE_COOKIES=True", output)

    def test_production_rejects_wildcard_allowed_hosts(self):
        self.assert_settings_rejected(
            "ALLOWED_HOSTS must be set",
            HORILLA_ENV="production",
            DEBUG="0",
            SECRET_KEY=CI_SECRET_KEY,
            ALLOWED_HOSTS="*",
            DB_INIT_PASSWORD=VALID_DB_INIT_PASSWORD,
        )

    def test_production_rejects_documented_db_init_password(self):
        self.assert_settings_rejected(
            "DB_INIT_PASSWORD must be changed",
            HORILLA_ENV="production",
            DEBUG="0",
            SECRET_KEY=CI_SECRET_KEY,
            ALLOWED_HOSTS=VALID_HOSTS,
            DB_INIT_PASSWORD=DOCUMENTED_DEFAULT_DB_INIT_PASSWORD,
        )

    def test_production_rejects_missing_secret_key(self):
        self.assert_settings_rejected(
            "SECRET_KEY is missing",
            HORILLA_ENV="production",
            DEBUG="0",
            SECRET_KEY="",
            ALLOWED_HOSTS=VALID_HOSTS,
            DB_INIT_PASSWORD=VALID_DB_INIT_PASSWORD,
        )

    def test_unset_mode_with_debug_false_fails_closed(self):
        self.assert_settings_rejected(
            "ALLOWED_HOSTS must be set",
            HORILLA_ENV="",
            DEBUG="0",
            SECRET_KEY=CI_SECRET_KEY,
            ALLOWED_HOSTS="*",
            DB_INIT_PASSWORD=DOCUMENTED_DEFAULT_DB_INIT_PASSWORD,
        )

    def test_unknown_mode_fails_closed(self):
        self.assert_settings_rejected(
            "ALLOWED_HOSTS must be set",
            HORILLA_ENV="staging",
            DEBUG="1",
            SECRET_KEY=CI_SECRET_KEY,
            ALLOWED_HOSTS="*",
            DB_INIT_PASSWORD=DOCUMENTED_DEFAULT_DB_INIT_PASSWORD,
        )

    def test_subprocess_results_do_not_mutate_parent_environment(self):
        result = self.load_settings(
            HORILLA_ENV="test",
            DEBUG="0",
            SECRET_KEY=CI_SECRET_KEY,
        )
        self.assertEqual(result.returncode, 0, result.stderr[-2000:])
        self.assertEqual(dict(os.environ), self._environment_snapshot)
