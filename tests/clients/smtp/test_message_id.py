"""Tests for the Message-ID of outgoing mail."""

from unittest import TestCase

from email_profile.clients.smtp.client import _build_message


class TestOutgoingMessageId(TestCase):
    def test_generated_from_sender_domain(self):
        message = _build_message(sender="a@example.com", to="b@x", subject="s")

        self.assertTrue(message["Message-ID"].endswith("@example.com>"))

    def test_caller_header_wins(self):
        message = _build_message(
            sender="a@example.com",
            to="b@x",
            subject="s",
            headers={"Message-ID": "<mine@x>"},
        )

        self.assertEqual(message["Message-ID"], "<mine@x>")
