"""Workers reuse their connection across mailboxes."""

import tempfile
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from email_profile import Email, StorageSQLite
from email_profile.clients.imap.sync import Sync
from tests.conftest import make_fake_client


class TestConnectionReuse(TestCase):
    def setUp(self):
        self.fake = make_fake_client(
            mailboxes=[
                b'(\\HasNoChildren) "/" "INBOX"',
                b'(\\HasNoChildren) "/" "Sent"',
                b'(\\HasNoChildren) "/" "Archive"',
            ]
        )
        self.fake.uid.side_effect = lambda *_a: ("OK", [b""])

        patcher = patch(
            "email_profile.clients.imap.client.imaplib.IMAP4_SSL",
            return_value=self.fake,
        )
        self.connect = patcher.start()
        self.addCleanup(patcher.stop)

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.storage = StorageSQLite(Path(tmp.name) / "mail.db")

        self.app = Email("imap.x", "u", "p").connect()
        self.connect.reset_mock()

    def _sync(self):
        return Sync(self.app._session).orchestrate(self.storage, max_workers=1)

    def test_one_login_for_all_mailboxes(self):
        self._sync()

        self.assertEqual(self.connect.call_count, 1)
        self.assertEqual(self.fake.logout.call_count, 1)

    def test_reconnects_after_a_failure(self):
        select = [("OK", [b"1"])] * 20
        self.fake.select.side_effect = [OSError("dropped"), *select]

        with patch("email_profile.clients.imap.sync.time.sleep"):
            self._sync()

        self.assertEqual(self.connect.call_count, 2)
        self.assertEqual(self.fake.logout.call_count, 2)
