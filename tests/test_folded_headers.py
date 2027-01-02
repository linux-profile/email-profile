"""Folded headers are returned on one line."""

from unittest import TestCase

from email_profile.serializers.email import Message

RAW = (
    b"Subject: a long subject that was\r\n folded\r\n"
    b"References: <a@x>\r\n <b@x>\r\n"
    b"X-Note: one\r\n two\r\n\r\nbody\r\n"
)


class TestFoldedHeaders(TestCase):
    def setUp(self):
        self.message = Message.from_raw(uid="1", mailbox="INBOX", raw=RAW)

    def test_subject(self):
        self.assertEqual(
            self.message.subject, "a long subject that was folded"
        )

    def test_other_headers(self):
        self.assertEqual(self.message.references, "<a@x> <b@x>")
        self.assertEqual(self.message.headers["X-Note"], "one two")
