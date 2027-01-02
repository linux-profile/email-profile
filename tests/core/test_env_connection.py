"""Tests for the port and TLS settings read from the environment."""

import os
from unittest import TestCase
from unittest.mock import patch

from email_profile import Email
from email_profile.core.credentials import EmailFactories

BASE = {"EMAIL_USERNAME": "a@gmail.com", "EMAIL_PASSWORD": "p"}


def _read(extra, **kwargs):
    with patch.dict(os.environ, {**BASE, **extra}, clear=True):
        return EmailFactories.from_env(load_dotenv=False, **kwargs)


class TestEnvConnection(TestCase):
    def test_port_and_ssl_with_server(self):
        creds = _read(
            {
                "EMAIL_SERVER": "127.0.0.1",
                "EMAIL_IMAP_PORT": "1143",
                "EMAIL_IMAP_SSL": "false",
            }
        )

        self.assertEqual((creds.port, creds.ssl), (1143, False))

    def test_port_and_ssl_override_discovery(self):
        creds = _read({"EMAIL_IMAP_PORT": "143", "EMAIL_IMAP_SSL": "0"})

        self.assertEqual((creds.port, creds.ssl), (143, False))

    def test_empty_values_keep_defaults(self):
        creds = _read(
            {
                "EMAIL_SERVER": "imap.x",
                "EMAIL_IMAP_PORT": "",
                "EMAIL_IMAP_SSL": "",
            }
        )

        self.assertEqual((creds.port, creds.ssl), (993, True))

    def test_argument_wins_over_variable(self):
        creds = _read({"EMAIL_IMAP_PORT": "1143"}, port=2000)

        self.assertEqual(creds.port, 2000)

    def test_invalid_values_raise(self):
        for extra in ({"EMAIL_IMAP_PORT": "abc"}, {"EMAIL_IMAP_SSL": "maybe"}):
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                _read(extra)

    def test_client_keeps_discovered_port_and_ssl(self):
        env = {"EMAIL_USERNAME": "a@pm.me", "EMAIL_PASSWORD": "p"}

        with patch.dict(os.environ, env, clear=True):
            app = Email.from_env(load_dotenv=False)

        self.assertEqual((app.port, app.ssl), (1143, False))

    def test_client_uses_the_given_storage(self):
        storage = object()

        with patch.dict(os.environ, BASE, clear=True):
            app = Email.from_env(load_dotenv=False, storage=storage)

        self.assertIs(app.storage, storage)
