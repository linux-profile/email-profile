"""What the library does when the server, the network or the data fails."""

import smtplib
import tempfile
from pathlib import Path
from unittest import TestCase
from unittest.mock import MagicMock, patch

from email_profile import (
    ConnectionFailure,
    Email,
    QuotaExceeded,
    StorageSQLite,
)
from email_profile.clients.imap.parser import FetchParser
from email_profile.clients.imap.sync import Sync
from email_profile.clients.smtp.client import SmtpClient
from email_profile.core.types import SMTPHost
from email_profile.serializers.email import Message
from tests.conftest import make_fake_client

IMAP_SSL = "email_profile.clients.imap.client.imaplib.IMAP4_SSL"
SMTP_SSL = "email_profile.clients.smtp.client.smtplib.SMTP_SSL"


def _entry(uid: int, body: bytes) -> tuple[bytes, bytes]:
    return (b"%d (UID %d FLAGS () RFC822 {%d}" % (uid, uid, len(body)), body)


class TestConnectionErrors(TestCase):
    def test_unreachable_server(self):
        with (
            patch(IMAP_SSL, side_effect=TimeoutError("timed out")),
            self.assertRaisesRegex(ConnectionFailure, "imap.x:993.*timed out"),
        ):
            Email("imap.x", "u", "p").connect()

    def test_wrong_password(self):
        fake = make_fake_client()
        fake.login.side_effect = OSError("AUTHENTICATIONFAILED")

        with (
            patch(IMAP_SSL, return_value=fake),
            self.assertRaisesRegex(ConnectionFailure, "AUTHENTICATIONFAILED"),
        ):
            Email("imap.x", "u", "p").connect()


class TestSmtpErrors(TestCase):
    def _client(self):
        return SmtpClient(
            host=SMTPHost("smtp.x"), user="a@x.test", password="p"
        )

    def test_authentication_failure_is_raised(self):
        smtp = MagicMock()
        smtp.login.side_effect = smtplib.SMTPAuthenticationError(535, b"no")

        with (
            patch(SMTP_SSL, return_value=smtp),
            self.assertRaises(smtplib.SMTPAuthenticationError),
        ):
            self._client().connect()

    def test_rejected_recipient_is_raised(self):
        smtp = MagicMock()
        smtp.send_message.side_effect = smtplib.SMTPRecipientsRefused(
            {"b@x": (550, b"unknown")}
        )

        with (
            patch(SMTP_SSL, return_value=smtp),
            patch("email_profile.retry.time.sleep"),
            self._client() as client,
            self.assertRaises(smtplib.SMTPRecipientsRefused),
        ):
            client.send(MagicMock())

    def test_transient_failure_is_retried(self):
        smtp = MagicMock()
        smtp.send_message.side_effect = [
            smtplib.SMTPServerDisconnected("busy"),
            {},
        ]

        with (
            patch(SMTP_SSL, return_value=smtp),
            patch("email_profile.retry.time.sleep"),
            self._client() as client,
        ):
            client.send(MagicMock())

        self.assertEqual(smtp.send_message.call_count, 2)


class TestSyncFailures(TestCase):
    def setUp(self):
        self.fake = make_fake_client()
        patcher = patch(IMAP_SSL, return_value=self.fake)
        patcher.start()
        self.addCleanup(patcher.stop)

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.storage = StorageSQLite(Path(tmp.name) / "mail.db")

        self.app = Email("imap.x", "u", "p").connect()
        self.addCleanup(self.app.close)

    def _sync(self):
        return Sync(self.app._session).sync(
            self.app.inbox, self.storage, skip_duplicates=False
        )

    def test_network_drop_keeps_what_was_saved(self):
        body = b"Message-ID: <a@x>\r\n\r\nHi.\r\n"
        calls = []

        def side(command, *args):
            if command.upper() == "SEARCH":
                return ("OK", [b"1 2"])

            calls.append(args[0])

            if args[0] == "1":
                return ("OK", [_entry(1, body), b")"])

            raise OSError("connection reset")

        self.fake.uid.side_effect = side

        with (
            patch("email_profile.clients.imap.sync.CHUNK_FETCH", 1),
            patch("email_profile.retry.time.sleep"),
            self.assertRaises(OSError),
        ):
            self._sync()

        self.assertEqual(self.storage.ids("INBOX"), {"<a@x>"})

    def test_quota_exceeded_is_raised_and_not_retried(self):
        def side(command, *_args):
            if command.upper() == "SEARCH":
                return ("OK", [b"1"])

            return ("NO", [b"[OVERQUOTA] mailbox full"])

        self.fake.uid.side_effect = side

        with self.assertRaises(QuotaExceeded):
            self._sync()


class TestMalformedData(TestCase):
    def test_garbage_entries_are_ignored(self):
        fetched = [b")", ("only-one",), (b"no uid here", b"x"), None]

        self.assertEqual(list(FetchParser.iter_entries(fetched)), [])

    def test_message_without_headers(self):
        message = Message.from_raw(uid="1", mailbox="INBOX", raw=b"garbage")

        self.assertFalse(message.subject)
        self.assertIsNone(message.date)
        self.assertTrue(message.message_id)

    def test_invalid_date_and_truncated_attachment(self):
        raw = (
            b"Date: not-a-date\r\n"
            b'Content-Type: multipart/mixed; boundary="b"\r\n\r\n'
            b"--b\r\n"
            b'Content-Disposition: attachment; filename="a.bin"\r\n'
            b"Content-Transfer-Encoding: base64\r\n\r\n"
            b"AAAA"
        )

        message = Message.from_raw(uid="1", mailbox="INBOX", raw=raw)

        self.assertIsNone(message.date)
        self.assertEqual(
            [item.file_name for item in message.attachments], ["a.bin"]
        )
