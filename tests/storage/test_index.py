"""Tests for the lightweight (message_id, mailbox) listing."""

import tempfile
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from email_profile import StorageSQLite
from email_profile.core.abc import StorageABC
from email_profile.serializers.raw import RawSerializer


class TestStorageIndex(TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.storage = StorageSQLite(Path(self._tmp.name) / "mail.db")

        for uid, mailbox in (("1", "INBOX"), ("2", "Sent")):
            self.storage.save(
                RawSerializer(
                    message_id="<a@x>", uid=uid, mailbox=mailbox, file=b"x"
                )
            )

    def tearDown(self):
        self._tmp.cleanup()

    def test_lists_every_mailbox_of_a_message(self):
        self.assertEqual(
            sorted(self.storage.index()),
            [("<a@x>", "INBOX"), ("<a@x>", "Sent")],
        )

    def test_filters_by_mailbox(self):
        self.assertEqual(self.storage.index("Sent"), [("<a@x>", "Sent")])

    def test_does_not_load_bodies(self):
        with patch.object(self.storage, "get") as get:
            self.storage.index()

        get.assert_not_called()

    def test_default_implementation_for_custom_storages(self):
        pairs = StorageABC.index(self.storage, "INBOX")

        self.assertEqual(pairs, [("<a@x>", "INBOX")])
